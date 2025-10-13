#!/usr/bin/env python3
"""
Quick test to debug the control panel issue
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from network.hrr_network import HRRNetwork
from utils.config import NetworkConfig
from nest_visualization.brian2_adapter import Brian2DataAdapter
from nest_visualization.nest_gui import NestStyleGUI

def test_run_trial():
    """Test just the core run trial functionality"""
    print("🧪 Testing control panel core functionality...")

    # Create network
    config = NetworkConfig()
    brian2_config = config.to_brian2_dict()
    brian2_config['eta_forward'] = 0.01
    brian2_config['eta_backward'] = 0.01
    network = HRRNetwork(brian2_config)

    # Create adapter and GUI
    data_adapter = Brian2DataAdapter(network)
    gui = NestStyleGUI(data_adapter)

    # Test simulation
    print("🔧 Running first simulation...")
    results1 = network.run_simulation(duration=300, word="cat")
    print(f"Results1: {len(results1['repr_spikes'].t)} repr spikes")

    # Update display
    print("🔧 Updating display...")
    gui.update_display(results1)
    print("✅ First update complete")

    # Test second simulation (like control panel would do)
    print("🔧 Running second simulation...")
    results2 = network.run_simulation(duration=300, word="dog")
    print(f"Results2: {len(results2['repr_spikes'].t)} repr spikes")

    # Update display again
    print("🔧 Updating display again...")
    gui.update_display(results2)
    print("✅ Second update complete")

    # Show
    print("🎯 Showing GUI...")
    gui.show()

if __name__ == "__main__":
    test_run_trial()