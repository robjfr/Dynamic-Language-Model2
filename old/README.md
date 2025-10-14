# Old/Experimental Code

This directory contains inactive development branches and experimental code that are not part of the current active development.

## Contents

### Main Interface Files (Inactive)
- `main.py` - Original main interface
- `interactive_main.py` - Early interactive version
- `nest_style_main.py` - Earlier NEST experiment

### Test/Development Files
- `test_control_panel.py` - Control panel testing
- `test_plot.py` - Plotting tests
- `test_plot.png` - Test plot output

### Old Visualization System
- `visualization/` - Earlier visualization implementation (replaced by `nest_visualization/`)
- `nest_style_plotter.py` - Early NEST-style plotting class (replaced by nest_visualization/nest_gui.py)

## Current Active Development

The active development now uses:
- `nest_interactive_main.py` - Current NEST-style interface
- `nest_visualization/` - Current NEST GUI system with nest_gui.py and nest_control_panel.py
- `network/hrr_network.py` - Core network with dual time-constant Vogels STDP
- `utils/` - Utility functions

This organization keeps the workspace clean while preserving the experimental code for reference.