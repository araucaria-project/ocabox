import asyncio
import logging
import os
from serverish.base import dt_utcnow_array, ServerishError
from serverish.messenger.msg_publisher import MsgPublisher

from ob.planrunner.abstract_base import AbstractBase
from datetime import datetime
from typing import Dict, List, Any, Callable, Optional

logger = logging.getLogger(__name__.rsplit('.')[-1])


class BaseSubCommand(AbstractBase):

    # Reporting an error must never hold up, let alone interrupt, the procedure which reports it
    # (it may be on its way to close the dome). serverish retries a publish whose ack is late, each
    # attempt with its own timeout - the deadline bounds the whole call.
    STATUS_ERROR_PUBLISH_TIMEOUT = 5.0  # [s] one attempt
    STATUS_ERROR_PUBLISH_DEADLINE = 15.0  # [s] the whole report

    def __init__(
            self, id: str, name: str, telescope: 'Telescope', info_callback: Dict[str, Callable], uobi: int,
            instr_id: Optional[str] = None, param: Dict[str, Any] | None = None) -> None:
        self.uobi = uobi
        self.instr_id = instr_id
        super().__init__(
            id=id, name=name, info_callback=info_callback,
            telescope=telescope, c_type='subcommand', param=param
        )

        self._mk_folder(self.log_night_folder)

    def create_sub_command_string(self, **kw):
        k = ''
        if kw:
            for n in kw.keys():
                if n != 'seq_data':
                    k = f'{k} {n}={kw[n]}'
                    self.param['plan_status'].upd_static_kwargs(id=self.id, field=n, value=kw[n])

        self.info_callback['c_subcommands'](f'{self.id};{self.name};;{k}')

    async def arun(self) -> int:
        raise NotImplementedError

    async def focusing_results_pub(self, data: Dict) -> None:
        focusing_results_pub = self.get_publish(stream='data', field='focusing_result', instr_id=self.instr_id)
        if focusing_results_pub is not None:
            try:
                async with asyncio.timeout(self.STATUS_ERROR_PUBLISH_DEADLINE):
                    await focusing_results_pub.publish(data=data,  timeout=self.STATUS_ERROR_PUBLISH_TIMEOUT)
                logger.info(f'Done publishing focusing results.')
            except (ServerishError, TimeoutError) as e:
                logger.error(f'Nats status_error_publish failed, the error is not reported: {e!r}')
        else:
            logger.error(f'Can not get focusing results subject, result not published')

    async def status_error_publish(
            self, level: str, description: str, plan_runner_quits: bool) -> None:
        levels = ['minor', 'major', 'critical']
        logger.info(f'Starting publishing status error.')
        data = {
            'subcommand_id': self.id,
            'uobi': self.uobi,
            'telescope': self.telescope.id,
            'subcommand_name':  self.name,
            'error_level': level,
            'error_description': description,
            'plan_runner_quits': plan_runner_quits,
            'error_time': dt_utcnow_array()
        }

        logger.info(data)
        logger.info(self.status_error_pub)
        try:
            async with asyncio.timeout(self.STATUS_ERROR_PUBLISH_DEADLINE):
                await self.status_error_pub.publish(data=data, timeout=self.STATUS_ERROR_PUBLISH_TIMEOUT)
            logger.info(f'Done publishing status error.')
        except (ServerishError, TimeoutError) as e:  # ServerishError: every way serverish can fail to publish
            logger.error(f'Nats status_error_publish failed, the error is not reported: {e!r}')

    @property
    def fits_main_folder(self) -> str:
        try:
            base_fits_folder = os.path.expanduser(
                self.telescope.observatory.get_site_configuration()['global']['paths']['base_fits_dir']
            )
            tel_config = self.telescope.observatory.get_telescopes_configuration()
            instr_dir = tel_config[self.telescope.id]['observatory']['components'][self.instr_id]['dir']
            return os.path.join(str(base_fits_folder), str(instr_dir))
        except (LookupError, ValueError, TypeError) as e:
            logger.error(f'Can not get fits main folder: {e}')
            raise RuntimeError

    @property
    def fits_raw_folder_name(self) -> str:
        return 'raw'

    @property
    def fits_focus_folder(self) -> str:
        return os.path.join(self.fits_main_folder, f'focus')

    @property
    def fits_focus_folder_actual(self) -> str:
        return os.path.join(self.fits_focus_folder, f'actual')
