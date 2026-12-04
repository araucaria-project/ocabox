from __future__ import annotations
import logging
from typing import Callable, Dict, List
from ocaboxapi.telescopecomponent import TelescopeComponent, OcaBoxParam
import time

logger = logging.getLogger(__name__.rsplit('.')[-1])


class FilterWheel(TelescopeComponent):

    position = OcaBoxParam(default=0, doc="Filterwheel position")
    focusoffsets = OcaBoxParam(default=None, doc="Filter focus offsets")
    names = OcaBoxParam(default=None, doc="Filter names")

    async def aget_focusoffsets(self, time_of_data_tolerance: float | None = None) -> List[int]:
        logger.debug(f'Getting filtrers focus offsets from {self.tel_addr}')
        ret = await self.aget_value('focusoffsets', time_of_data_tolerance=time_of_data_tolerance)
        return ret

    async def asubscribe_focusoffsets(self, callback: Callable | None = None, time_of_data_tolerance: float | None = None):
        logger.debug(f'Subscribing filtrers focus offsets from {self.tel_addr}')
        return await self.subscribe('focusoffsets', callback=callback, time_of_data_tolerance=time_of_data_tolerance)

    """
    async def aget_names(self, time_of_data_tolerance: float | None = None) -> List[str]:
        logger.debug(f'Getting filter names from {self.tel_addr}')
        ret = await self.aget_value('names', time_of_data_tolerance=time_of_data_tolerance)
        return ret"""

    async def asubscribe_names(self, callback: Callable | None = None, time_of_data_tolerance: float | None = None):
        logger.debug(f'Subscribing filter names from {self.tel_addr}')
        return await self.subscribe('names', callback=callback, time_of_data_tolerance=time_of_data_tolerance)

    async def aget_position(self, time_of_data_tolerance: float | None = None) -> int:
        logger.debug(f'Getting filterwheel position from {self.tel_addr}')
        ret = await self.aget_value('position', time_of_data_tolerance=time_of_data_tolerance)
        return ret

    async def asubscribe_position(self, callback: Callable | None = None, time_of_data_tolerance: float | None = None):
        logger.debug(f'Subscribing filterwheel position from {self.tel_addr}')
        return await self.subscribe('position', callback=callback, time_of_data_tolerance=time_of_data_tolerance)

    async def aput_position(self, pos: int) -> None:
        logger.debug(f'Putting filterwheel position to {self.tel_addr}')
        await self.aput_value('position', Position=pos, request_timeout=time.time() + 120)

    # I would not name it `aget_names_temp`, just `aget_names`. Then everybody can use it and will not notice
    # the change in the implementation.
    async def aget_names(self, time_of_data_tolerance: float | None = None) -> Dict:
        # TODO BTW, in certain moment we have to rename and define properly slots in filterwheel.
        # Maybe at that moment we will get rid of hardcoded filters in here.
        logger.debug(f'Getting filter names from {self.tel_addr}')
        # that will cange soon - we are going to add diffuser filters
        # see: https://github.com/araucaria-project/oca-problems/issues/38
        if self.telescope.id == 'dev':
            dev_dict = {}
            dev_list = await self.aget_value('names', time_of_data_tolerance=time_of_data_tolerance)
            for n, m in enumerate(dev_list):
                dev_dict[f'{m}'] = n
        else:
            dev_dict = {}

        # TODO: To już jest w konfigu
        filters_temp = {'zb08': {'u': 0, 'g': 1, 'r': 2, 'i': 3, 'z': 4, 'B': 5, 'V': 6, 'Ic': 7},
                        'jk15': {'empty': 0, 'u_s': 1, 'b_s': 2, 'v_s': 3, 'y_s': 4,
                                 'Hb_w': 5, 'Hb_n': 6, 'Ha_w': 7, 'Ha_n': 8,
                                 'u': 9, 'g': 10, 'r': 11, 'i': 12, 'z': 13, 'B': 14, 'V': 15, 'Ic': 16},
                        'wk06': {'u_s': 0, 'b_s': 1, 'v_s': 2, 'y_s': 3, 'Hb_w': 4, 'Hb_n': 5, 'B': 6,
                                 'V': 7, 'Ic': 8, 'empty': 9},
                        'iris': {'J': 8, 'H': 7, 'K': 5},
                        'wg25': {'1': 1},
                        'dev': dev_dict
                        }
        tel_id = self.telescope.id
        if self.telescope.id in filters_temp.keys():
            ret = filters_temp[tel_id]
        else:
            ret = {}
        return ret
