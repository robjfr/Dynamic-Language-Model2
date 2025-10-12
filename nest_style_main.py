#!/usr/bin/env python3
"""
NEST-style Visualization for Brian2 HRR Network
Simple, direct approach: Brian2 simulation + NEST visualization
"""

import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from network.hrr_network import HRRNetwork
from utils.config import NetworkConfig
from nest_visualization.brian2_adapter import Brian2DataAdapter
from nest_visualization.nest_gui import NestStyleGUI


def main():
    """Launch Brian2 simulation with NEST-style visualization"""
    print("🚀 NEST-style Visualization for Brian2 HRR Network")
    print("=" * 60)
    print("This uses the proven NEST visualization approach with Brian2 simulation")
    print("")

    try:
        # 1. Create Brian2 network (same as before)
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

        # 3. Create NEST-style GUI
        print("🎨 Creating NEST-style visualization...")
        gui = NestStyleGUI(data_adapter)
        print("✅ NEST-style GUI created")

        # 4. Run simulation and display results
        word = "cat"
        print(f"⚡ Running simulation for word: '{word}'")

        # Run Brian2 simulation
        results = network.run_simulation(duration=300, word=word)
        print(f"✅ Simulation complete: {len(results['repr_spikes'].t)} repr spikes")

        # Update display with results
        print("📊 Updating NEST-style display...")
        gui.update_display(results)
        print("✅ Display updated")

        # Show the visualization
        print("🎯 Showing NEST-style visualization...")
        print("Close the plot window to exit.")
        gui.show()

    except Exception as e:
        print(f"❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    success = main()
    if success:
        print("✅ NEST-style visualization completed successfully!")
    else:
        print("❌ NEST-style visualization failed!")
        sys.exit(1)