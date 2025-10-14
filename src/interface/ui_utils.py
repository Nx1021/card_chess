import numpy as np
import pygame

from src.interface.gui import StyleDict
from typing import Optional
from .gui import ButtonBase, StyleDictParaType, _CCGUIBase, CCGUI, CCGUIManager, ButtonBase, DraggableButton, RectLike
from .card_container import CardContainer
from ..service.cardchess_base import PieceBase
from ..service.camp import CampBase
from ..service.player import Player

