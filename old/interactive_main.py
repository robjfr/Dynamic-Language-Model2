#!/usr/bin/env python3
"""
Interactive Brian2 HRR Network - Launch Script
Launch the interactive control panel for real-time network experimentation
"""

import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from visualization.interactive_control import launch_interactive_controller

def main():
    """Launch the interactive network controller"""
    print("🎮 Interactive Brian2 HRR Network Controller")
    print("=" * 50)
    print("This will launch an interactive control panel where you can:")
    print("• Adjust network parameters in real-time")
    print("• Test different words and sequences")
    print("• Monitor network state and learning")
    print("• Analyze cross-letter activation patterns")
    print("• Debug the competitive multi-delay STDP")
    print("")
    print("Controls:")
    print("• Sliders: Adjust inhibition, weights, input current, learning rate")
    print("• Text input: Change the word to simulate")
    print("• Buttons: Run trials, reset network, analyze patterns")
    print("• Checkboxes: Enable/disable learning and auto-reset")
    print("")
    print("🚀 Launching interactive controller...")

    try:
        controller = launch_interactive_controller()
        print("✅ Interactive controller launched successfully!")
        return controller

    except Exception as e:
        print(f"❌ Failed to launch controller: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    controller = main()