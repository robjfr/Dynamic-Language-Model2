"""
NEST-style visualization package for Brian2 simulations
Direct port of proven NEST visualization approach
"""

from .brian2_adapter import Brian2DataAdapter
from .brian2_gui import NestStyleGUI
from .brian2_control_panel import NestStyleControlPanel

__all__ = ['Brian2DataAdapter', 'NestStyleGUI', 'NestStyleControlPanel']