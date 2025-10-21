#!/usr/bin/env python3
"""
Complete NEST-style Interactive System for Brian2 HRR Network
Combines proven NEST visualization + control panel with Brian2 simulation
"""

import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from network.brian2_inhib_network import HRRNetwork
from utils.config import NetworkConfig
from nest_visualization.brian2_adapter import Brian2DataAdapter
from nest_visualization.brian2_gui import NestStyleGUI
from nest_visualization.brian2_control_panel import NestStyleControlPanel


def main():
    """Launch complete NEST-style interactive system"""
    print("🎮 Complete NEST-style Interactive System for Brian2 HRR Network")
    print("=" * 70)
    print("This combines the proven NEST visualization + control panel approach")
    print("with Brian2 simulation for reliable, interactive network exploration")
    print("")

    try:
        # 1. Create Brian2 network
        print("🔧 Setting up Brian2 HRR network...")
        config = NetworkConfig()
        brian2_config = config.to_brian2_dict()

        # Set competitive multi-delay STDP parameters
        brian2_config['eta_forward'] = 0.01
        brian2_config['eta_backward'] = 0.01

        network = HRRNetwork(brian2_config)
        print("✅ Brian2 network created")

        # 2. Create Brian2 data adapter
        print("🔄 Creating Brian2 data adapter...")
        data_adapter = Brian2DataAdapter(network)
        print("✅ Data adapter created")

        # 3. Create NEST-style visualization GUI
        print("🎨 Creating NEST-style visualization...")
        gui = NestStyleGUI(data_adapter)
        gui.set_data_adapter_ref(data_adapter)  # Set reference for synapse access
        print("✅ NEST-style GUI created")

        # 4. Create NEST-style control panel
        print("🎮 Creating NEST-style control panel...")
        control_panel = NestStyleControlPanel(network, data_adapter, gui)
        print("✅ NEST-style control panel created")

        # 5. Initialize display without running simulation
        print("⚡ Initializing display (no simulation until 'Run Trial' clicked)...")
        control_panel._update_status("Ready: Click 'Run Trial' to start")
        print("✅ Display initialized - waiting for user input")

        # 6. Show both windows
        print("🎯 Launching NEST-style interactive system...")
        print("")
        print("Two windows will appear:")
        print("  📊 Main Window: NEST-style visualization (raster + histograms)")
        print("  🎮 Control Panel: Interactive controls (word input, parameters, buttons)")
        print("")
        print("Instructions:")
        print("  • Use control panel to change words and run trials")
        print("  • Adjust sliders to modify network parameters in real-time")
        print("  • Reset network to apply learning rate changes")
        print("  • Close both windows to exit")
        print("")

        # Note: matplotlib.pyplot.show() handles both windows automatically
        import matplotlib.pyplot as plt
        plt.show()

        print("✅ NEST-style interactive system completed!")

    except Exception as e:
        print(f"❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    success = main()
    if success:
        print("🎉 NEST-style interactive system session complete!")
    else:
        print("❌ NEST-style interactive system failed!")
        sys.exit(1)