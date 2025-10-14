"""
NEST-style Control Panel adapted for Brian2 HRR Network
Direct port of working NEST control approach
"""

import matplotlib.pyplot as plt
from matplotlib.widgets import Button, TextBox, Slider, CheckButtons
import numpy as np
import os


class NestStyleControlPanel:
    """Complete control panel ported from working NEST version"""

    def __init__(self, brian2_network, data_adapter, gui):
        print("🔍 Creating NEST-style control panel for Brian2...")

        self.network = brian2_network
        self.data_adapter = data_adapter
        self.gui = gui  # Reference to main visualization GUI

        # Current parameters
        self.current_word = ""  # Start with empty word - user must type one
        self.current_results = None

        # Control widgets storage (NEST-style)
        self.widgets = {}
        self.sliders = {}
        self.textboxes = {}
        self.buttons = {}

        # Setup the control panel
        self._create_control_window()
        self._setup_simulation_controls()
        self._setup_parameter_controls()

        # Initialize GUI references for synapse display
        self.gui.show_synapses = self.show_synapses
        self.gui.synapse_threshold = self.synapse_threshold
        self.gui.auto_follow_latest = self.auto_follow_latest
        self.gui.show_inhibitory_holes = self.show_inhibitory_holes
        self.gui.inhibitory_hole_threshold = self.inhibitory_hole_threshold

        print("✅ NEST-style control panel created")

    def _create_control_window(self):
        """Create separate figure for controls (NEST-style)"""
        self.control_fig = plt.figure(figsize=(4, 8))
        self.control_fig.canvas.manager.set_window_title('Brian2 HRR Network Controls')

        # Main control area
        self.control_ax = self.control_fig.add_subplot(111)
        self.control_ax.set_xlim(0, 1)
        self.control_ax.set_ylim(0, 1)
        self.control_ax.axis('off')

        # Title
        self.control_ax.text(0.5, 0.98, 'BRIAN2 HRR NETWORK CONTROLS',
                            ha='center', va='top', fontsize=12, fontweight='bold',
                            transform=self.control_ax.transAxes)

    def _setup_simulation_controls(self):
        """Setup simulation control buttons and inputs (NEST-style)"""

        # Word input textbox
        ax_word = plt.axes([0.1, 0.88, 0.8, 0.04], figure=self.control_fig)
        self.textboxes['word'] = TextBox(ax_word, 'Word: ', initial=self.current_word)
        self.textboxes['word'].on_submit(self._on_word_changed)

        # Run Trial button
        ax_run = plt.axes([0.1, 0.82, 0.35, 0.04], figure=self.control_fig)
        self.buttons['run_trial'] = Button(ax_run, 'Run Trial', color='lightgreen')
        self.buttons['run_trial'].on_clicked(self._on_run_trial)

        # Reset Network button
        ax_reset = plt.axes([0.55, 0.82, 0.35, 0.04], figure=self.control_fig)
        self.buttons['reset_network'] = Button(ax_reset, 'Reset Network', color='lightcoral')
        self.buttons['reset_network'].on_clicked(self._on_reset_network)

        # Status display
        ax_status = plt.axes([0.1, 0.76, 0.8, 0.04], figure=self.control_fig)
        ax_status.axis('off')
        self.status_text = ax_status.text(
            0.5, 0.5, 'Status: Ready',
            ha='center', va='center', fontsize=9,
            transform=ax_status.transAxes,
            bbox=dict(boxstyle="round,pad=0.2", facecolor="lightblue", alpha=0.7)
        )

        print("✅ Simulation controls setup")

    def _setup_parameter_controls(self):
        """Setup parameter control sliders (NEST-style)"""

        # Parameter title
        self.control_ax.text(0.5, 0.70, 'Network Parameters',
                            ha='center', va='center', fontsize=11, fontweight='bold',
                            transform=self.control_ax.transAxes)

        y_positions = [0.64, 0.58, 0.52, 0.46, 0.40]  # NEST-style spacing

        # Get current network values for accurate slider initialization
        current_values = self._get_current_network_values()

        # Lateral Inhibition slider (pA units)
        ax_lat_inh = plt.axes([0.1, y_positions[0], 0.8, 0.03], figure=self.control_fig)
        self.sliders['lateral_inhibition'] = Slider(
            ax_lat_inh, 'Lat. Inhib. (pA)', 0.1, 10.0,
            valinit=current_values['lateral_inhibition'], valfmt='%.1f'
        )
        self.sliders['lateral_inhibition'].on_changed(self._on_lateral_inhibition_changed)

        # Backward Weight slider (pA units)
        ax_back_w = plt.axes([0.1, y_positions[1], 0.8, 0.03], figure=self.control_fig)
        self.sliders['backward_weight'] = Slider(
            ax_back_w, 'E→I Weight (pA)', 1.0, 500.0,
            valinit=current_values['backward_weight'], valfmt='%.0f'
        )
        self.sliders['backward_weight'].on_changed(self._on_backward_weight_changed)

        # Input Current slider (pA units)
        ax_input_i = plt.axes([0.1, y_positions[2], 0.8, 0.03], figure=self.control_fig)
        self.sliders['input_current'] = Slider(
            ax_input_i, 'Input Curr. (pA)', 100, 2000,
            valinit=current_values['input_current'], valfmt='%.0f'
        )
        self.sliders['input_current'].on_changed(self._on_input_current_changed)

        # Learning Rate slider
        ax_learn_rate = plt.axes([0.1, y_positions[3], 0.8, 0.03], figure=self.control_fig)
        self.sliders['learning_rate'] = Slider(
            ax_learn_rate, 'Learn Rate', 0.001, 0.1,
            valinit=current_values['learning_rate'], valfmt='%.3f'
        )
        self.sliders['learning_rate'].on_changed(self._on_learning_rate_changed)

        # Background Poisson Rate slider (Hz units)
        ax_bg_rate = plt.axes([0.1, y_positions[4], 0.8, 0.03], figure=self.control_fig)
        self.sliders['background_rate'] = Slider(
            ax_bg_rate, 'Background (Hz)', 0.0, 50.0,
            valinit=current_values['background_rate'], valfmt='%.1f'
        )
        self.sliders['background_rate'].on_changed(self._on_background_rate_changed)

        # Synapse Display Controls
        self._setup_synapse_controls()

        print("✅ Parameter controls setup with current network values")

    def _setup_synapse_controls(self):
        """Setup synapse display controls"""
        # Synapse display title
        self.control_ax.text(0.5, 0.38, 'Synapse Display',
                            ha='center', va='center', fontsize=11, fontweight='bold',
                            transform=self.control_ax.transAxes)

        # Show synapses checkbox
        ax_synapse_check = plt.axes([0.1, 0.32, 0.8, 0.04], figure=self.control_fig)
        from matplotlib.widgets import CheckButtons
        self.synapse_checkbox = CheckButtons(ax_synapse_check, ['Show Synapses'], [False])
        self.synapse_checkbox.on_clicked(self._on_synapse_display_toggle)

        # Synapse weight threshold slider
        ax_synapse_thresh = plt.axes([0.1, 0.26, 0.8, 0.03], figure=self.control_fig)
        self.sliders['synapse_threshold'] = Slider(
            ax_synapse_thresh, 'Weight Thresh (pA)', 0.01, 100.0,
            valinit=1.0, valfmt='%.1f'
        )
        self.sliders['synapse_threshold'].on_changed(self._on_synapse_threshold_changed)

        # Auto-follow latest spikes checkbox
        ax_auto_follow = plt.axes([0.1, 0.20, 0.8, 0.04], figure=self.control_fig)
        self.auto_follow_checkbox = CheckButtons(ax_auto_follow, ['Auto Follow Latest'], [True])
        self.auto_follow_checkbox.on_clicked(self._on_auto_follow_toggle)

        # Inhibitory holes display controls
        self._setup_inhibitory_holes_controls()

        # Analysis controls
        self._setup_analysis_controls()

        # Initialize synapse display state
        self.show_synapses = False
        self.synapse_threshold = 1.0  # pA
        self.auto_follow_latest = True
        self.show_inhibitory_holes = False
        self.inhibitory_hole_threshold = 0.003  # Default threshold

        print("✅ Synapse display controls setup")

    def _setup_inhibitory_holes_controls(self):
        """Setup inhibitory holes display controls"""
        # Show inhibitory holes checkbox
        ax_inhib_holes_check = plt.axes([0.1, 0.14, 0.8, 0.04], figure=self.control_fig)
        self.inhibitory_holes_checkbox = CheckButtons(ax_inhib_holes_check, ['Show Inhibitory Holes'], [False])
        self.inhibitory_holes_checkbox.on_clicked(self._on_inhibitory_holes_display_toggle)

        # Inhibitory holes threshold slider
        ax_inhib_holes_thresh = plt.axes([0.1, 0.08, 0.8, 0.03], figure=self.control_fig)
        self.sliders['inhibitory_hole_threshold'] = Slider(
            ax_inhib_holes_thresh, 'Inhib Hole Thresh', 0.0, 0.15,
            valinit=0.003, valfmt='%.4f'
        )
        self.sliders['inhibitory_hole_threshold'].on_changed(self._on_inhibitory_hole_threshold_changed)

        print("✅ Inhibitory holes display controls setup")

    def _setup_analysis_controls(self):
        """Setup letter pair analysis controls"""
        # Letter Pair Analysis button
        ax_analysis = plt.axes([0.1, 0.02, 0.8, 0.04], figure=self.control_fig)
        self.buttons['analysis'] = Button(ax_analysis, 'Letter Pair Analysis', color='lightblue')
        self.buttons['analysis'].on_clicked(self._on_show_analysis_panel)

        print("✅ Analysis controls setup")

    def _get_current_network_values(self):
        """Get current values from the network for slider initialization"""
        current_values = {
            'lateral_inhibition': 1.0,  # Default fallback
            'backward_weight': 10.0,    # Default to 10 pA
            'input_current': 225.0,     # Default to 225 pA
            'learning_rate': 0.01,      # Default fallback
            'background_rate': 0.0      # Default to no background noise
        }

        try:
            if self.network:
                # Get lateral inhibition weight (convert nA to pA)
                if hasattr(self.network, 'lateral_inhibitory_synapses'):
                    lat_weight = float(self.network.lateral_inhibitory_synapses.w[0])
                    current_values['lateral_inhibition'] = lat_weight * 1000  # nA to pA

                # Get backward weight (extract from string if needed)
                if hasattr(self.network, 'backward_synapses'):
                    back_weight_str = str(self.network.backward_synapses.w)
                    if 'rand() * ' in back_weight_str:
                        # Extract number from 'rand() * 0.01' format
                        weight_val = float(back_weight_str.split('* ')[1])
                        current_values['backward_weight'] = weight_val * 1000  # nA to pA
                    else:
                        # If it's already a number
                        try:
                            weight_val = float(self.network.backward_synapses.w[0])
                            current_values['backward_weight'] = weight_val * 1000  # nA to pA
                        except:
                            pass

                # Get background Poisson rate
                if hasattr(self.network, 'config') and 'background_rate' in self.network.config:
                    bg_rate = self.network.config['background_rate']
                    # Convert from Hz to Hz (already in the right units)
                    if hasattr(bg_rate, 'value'):  # Brian2 quantity
                        current_values['background_rate'] = float(bg_rate.value)
                    else:
                        current_values['background_rate'] = float(bg_rate)

                print(f"🔧 Current network values: Lat={current_values['lateral_inhibition']:.1f}pA, "
                      f"E→I={current_values['backward_weight']:.0f}pA, "
                      f"Input={current_values['input_current']:.0f}pA, "
                      f"BG={current_values['background_rate']:.1f}Hz")

        except Exception as e:
            print(f"⚠️ Could not read current network values: {e}")
            print("🔧 Using default values for sliders")

        return current_values

    def sync_sliders_to_network(self):
        """Update slider positions to match current network state"""
        current_values = self._get_current_network_values()

        try:
            self.sliders['lateral_inhibition'].set_val(current_values['lateral_inhibition'])
            self.sliders['backward_weight'].set_val(current_values['backward_weight'])
            self.sliders['input_current'].set_val(current_values['input_current'])
            self.sliders['learning_rate'].set_val(current_values['learning_rate'])
            self.sliders['background_rate'].set_val(current_values['background_rate'])
            print("✅ Sliders synced to network values")
        except Exception as e:
            print(f"⚠️ Could not sync sliders: {e}")

    # Event handlers (NEST-style)
    def _on_word_changed(self, text):
        """Handle word input change"""
        self.current_word = text.strip().lower()
        self._update_status(f"Word changed to: '{self.current_word}'")
        print(f"🔤 Word changed to: '{self.current_word}'")

    def _on_run_trial(self, event):
        """Handle run trial button click"""
        print(f"🚀 Running trial for word: '{self.current_word}'")
        self._update_status(f"Running trial: '{self.current_word}'...")

        try:
            # Make sure data adapter has current network reference
            self.data_adapter.network = self.network

            # Run Brian2 simulation
            print(f"🔧 Running simulation for '{self.current_word}'...")
            results = self.network.run_simulation(duration=300, word=self.current_word)
            self.current_results = results

            print(f"🔧 Simulation complete, updating visualization...")

            # Update visualization with debug output
            self.gui.update_display(results)
            print(f"🔧 Visualization update complete")

            # Update status
            total_spikes = len(results['repr_spikes'].t) + len(results['inhib_spikes'].t)
            self._update_status(f"Trial complete: {total_spikes} total spikes")
            print(f"✅ Trial complete: {len(results['repr_spikes'].t)} repr spikes, {len(results['inhib_spikes'].t)} inhib spikes")

        except Exception as e:
            error_msg = f"Trial failed: {str(e)}"
            self._update_status(error_msg)
            print(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()

    def _on_reset_network(self, event):
        """Handle reset network button click"""
        print("🔄 Resetting Brian2 network...")
        self._update_status("Resetting network...")

        try:
            # Reset network (recreate it with current parameters)
            from utils.config import NetworkConfig
            config = NetworkConfig()
            brian2_config = config.to_brian2_dict()

            # Apply current slider values
            brian2_config['eta_forward'] = self.sliders['learning_rate'].val
            brian2_config['eta_backward'] = self.sliders['learning_rate'].val

            # Recreate network with current config
            from network.hrr_network import HRRNetwork
            self.network = HRRNetwork(brian2_config)

            # Update data adapter with new network
            self.data_adapter.network = self.network

            # Apply parameter values from sliders
            self._apply_all_parameters()

            # Sync sliders to show actual network values
            self.sync_sliders_to_network()

            # Clear the visualization to show reset state
            self._clear_visualization()

            self._update_status("Network reset complete")
            print("✅ Network reset complete")

        except Exception as e:
            error_msg = f"Reset failed: {str(e)}"
            self._update_status(error_msg)
            print(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()

    def _clear_visualization(self):
        """Clear the visualization after network reset"""
        try:
            # Clear all plot areas
            for ax_name in ['raster', 'excitatory_weights', 'inhibitory_weights', 'stats']:
                if ax_name in self.gui.axes:
                    ax = self.gui.axes[ax_name]
                    ax.clear()

                    # Add basic labels back
                    if ax_name == 'raster':
                        ax.set_title('Spike Raster (Letter-coded)')
                        ax.set_xlabel('Time (ms)')
                        ax.set_ylabel('Neuron Index')
                        ax.set_xlim(0, 300)
                        ax.set_ylim(0, 780)
                        ax.text(0.5, 0.5, 'Network Reset - Run Trial to See Activity',
                               ha='center', va='center', transform=ax.transAxes)
                    elif ax_name == 'excitatory_weights':
                        ax.set_title('Excitatory Weight Distribution')
                        ax.set_xlabel('Weight')
                        ax.set_ylabel('Count')
                    elif ax_name == 'inhibitory_weights':
                        ax.set_title('Inhibitory Weight Distribution')
                        ax.set_xlabel('Weight')
                        ax.set_ylabel('Count')
                    elif ax_name == 'stats':
                        ax.set_title('Statistics')
                        ax.text(0.1, 0.5, 'Network Reset', transform=ax.transAxes)

            # Redraw the visualization
            self.gui.fig.canvas.draw()
            print("✅ Visualization cleared after reset")

        except Exception as e:
            print(f"⚠️  Error clearing visualization: {e}")

    def _on_lateral_inhibition_changed(self, val):
        """Handle lateral inhibition slider change"""
        val_nA = val / 1000.0  # Convert pA to nA
        print(f"🔧 Lateral inhibition: {val:.1f} pA ({val_nA:.4f} nA)")
        try:
            if hasattr(self.network, 'lateral_inhibitory_synapses'):
                self.network.lateral_inhibitory_synapses.w = val_nA
                self._update_status(f"Lateral: {val:.1f} pA")
        except Exception as e:
            print(f"⚠️  Error setting lateral inhibition: {e}")

    def _on_backward_weight_changed(self, val):
        """Handle backward weight slider change"""
        val_nA = val / 1000.0  # Convert pA to nA
        print(f"🔧 E→I weight: {val:.0f} pA ({val_nA:.3f} nA)")
        try:
            if hasattr(self.network, 'backward_synapses'):
                # For Brian2, we need to set the weight distribution
                self.network.backward_synapses.w = f"rand() * {val_nA}"
                self._update_status(f"E→I: {val:.0f} pA")
        except Exception as e:
            print(f"⚠️  Error setting backward weight: {e}")

    def _on_input_current_changed(self, val):
        """Handle input current slider change"""
        print(f"🔧 Input current: {val:.0f} pA")
        # This will be applied on next trial
        self._update_status(f"Input: {val:.0f} pA")

    def _on_learning_rate_changed(self, val):
        """Handle learning rate slider change"""
        print(f"🔧 Learning rate: {val:.3f}")
        # This will be applied on next network reset
        self._update_status(f"Learn rate: {val:.3f}")

    def _on_background_rate_changed(self, val):
        """Handle background rate slider change"""
        print(f"🔧 Background rate: {val:.1f} Hz")
        if self.network and hasattr(self.network, 'set_background_rate'):
            self.network.set_background_rate(val)
        self._update_status(f"Background: {val:.1f}Hz")

    def _on_synapse_display_toggle(self, label):
        """Handle synapse display checkbox toggle"""
        self.show_synapses = not self.show_synapses
        print(f"🔧 Synapse display: {'ON' if self.show_synapses else 'OFF'}")
        self._update_status(f"Synapses: {'ON' if self.show_synapses else 'OFF'}")

        # Update GUI with current settings
        self.gui.show_synapses = self.show_synapses
        self.gui.synapse_threshold = self.synapse_threshold

        # Refresh display immediately - need to redraw the full raster plot, not just the view
        if hasattr(self.gui, 'current_spike_data') and self.gui.current_spike_data:
            # Convert current spike data to the format expected by _update_raster_plot
            nest_data = {
                'spike_times': self.gui.current_spike_data['spike_times'],
                'neuron_ids': self.gui.current_spike_data['neuron_ids']
            }
            self.gui._update_raster_plot(nest_data, disable_auto_follow=True)
            print("🔧 Refreshed raster plot with synapses")
        # Also refresh if we have any previous results stored
        elif hasattr(self, 'current_results') and self.current_results:
            self.gui.update_display(self.current_results)
            print("🔧 Refreshed with stored results")

    def _on_synapse_threshold_changed(self, val):
        """Handle synapse threshold slider change"""
        self.synapse_threshold = val
        print(f"🔧 Synapse threshold: {val:.1f} pA")
        self._update_status(f"Syn thresh: {val:.1f} pA")

        # Update GUI threshold
        self.gui.synapse_threshold = val

        # Refresh display if synapses are shown
        if self.show_synapses and hasattr(self.gui, 'current_spike_data') and self.gui.current_spike_data:
            # Convert current spike data to the format expected by _update_raster_plot
            nest_data = {
                'spike_times': self.gui.current_spike_data['spike_times'],
                'neuron_ids': self.gui.current_spike_data['neuron_ids']
            }
            self.gui._update_raster_plot(nest_data, disable_auto_follow=True)
            print("🔧 Refreshed raster plot with updated threshold")

    def _on_auto_follow_toggle(self, label):
        """Handle auto-follow latest spikes toggle"""
        self.auto_follow_latest = not self.auto_follow_latest
        print(f"🔧 Auto follow latest: {'ON' if self.auto_follow_latest else 'OFF'}")
        self._update_status(f"Auto follow: {'ON' if self.auto_follow_latest else 'OFF'}")

        # Update GUI setting
        self.gui.auto_follow_latest = self.auto_follow_latest

    def _on_inhibitory_holes_display_toggle(self, label):
        """Handle inhibitory holes display checkbox toggle"""
        self.show_inhibitory_holes = not self.show_inhibitory_holes
        print(f"🔧 Inhibitory holes display: {'ON' if self.show_inhibitory_holes else 'OFF'}")
        self._update_status(f"Inhib holes: {'ON' if self.show_inhibitory_holes else 'OFF'}")

        # Update GUI with current settings
        self.gui.show_inhibitory_holes = self.show_inhibitory_holes
        self.gui.inhibitory_hole_threshold = self.inhibitory_hole_threshold

        # Refresh display
        if hasattr(self.gui, 'current_spike_data') and self.gui.current_spike_data:
            # Convert current spike data to the format expected by _update_raster_plot
            nest_data = {
                'spike_times': self.gui.current_spike_data['spike_times'],
                'neuron_ids': self.gui.current_spike_data['neuron_ids']
            }
            self.gui._update_raster_plot(nest_data, disable_auto_follow=True)
            print("🔧 Refreshed raster plot with inhibitory holes")

    def _on_inhibitory_hole_threshold_changed(self, val):
        """Handle inhibitory hole threshold slider change"""
        self.inhibitory_hole_threshold = val
        print(f"🔧 Inhibitory hole threshold: {val:.4f}")
        self._update_status(f"Inhib thresh: {val:.4f}")

        # Update GUI threshold
        self.gui.inhibitory_hole_threshold = val

        # Refresh display if inhibitory holes are shown
        if self.show_inhibitory_holes and hasattr(self.gui, 'current_spike_data') and self.gui.current_spike_data:
            # Convert current spike data to the format expected by _update_raster_plot
            nest_data = {
                'spike_times': self.gui.current_spike_data['spike_times'],
                'neuron_ids': self.gui.current_spike_data['neuron_ids']
            }
            self.gui._update_raster_plot(nest_data, disable_auto_follow=True)
            print("🔧 Refreshed raster plot with updated inhibitory hole threshold")

    def _on_show_analysis_panel(self, event):
        """Handle letter pair analysis button click"""
        print("📊 Letter Pair Analysis button clicked")
        try:
            if hasattr(self.gui, 'show_letter_pair_analysis'):
                self.gui.show_letter_pair_analysis()
            else:
                print("❌ No letter pair analysis method available in GUI")
        except Exception as e:
            print(f"❌ Error showing letter pair analysis: {e}")
            import traceback
            traceback.print_exc()

    def _apply_all_parameters(self):
        """Apply all current slider values to the network"""
        try:
            # Apply lateral inhibition
            if hasattr(self.network, 'lateral_inhibitory_synapses'):
                self.network.lateral_inhibitory_synapses.w = self.sliders['lateral_inhibition'].val

            # Apply backward weights
            if hasattr(self.network, 'backward_synapses'):
                val = self.sliders['backward_weight'].val
                self.network.backward_synapses.w = f"rand() * {val}"

            print("✅ All parameters applied")

        except Exception as e:
            print(f"⚠️  Error applying parameters: {e}")

    def _update_status(self, message):
        """Update status display (NEST-style)"""
        self.status_text.set_text(f"Status: {message}")
        self.control_fig.canvas.draw_idle()

    def show(self):
        """Show the control panel"""
        plt.show()

    def get_current_parameters(self):
        """Get current parameter values"""
        return {
            'word': self.current_word,
            'lateral_inhibition': self.sliders['lateral_inhibition'].val,
            'backward_weight': self.sliders['backward_weight'].val,
            'input_current': self.sliders['input_current'].val,
            'learning_rate': self.sliders['learning_rate'].val
        }
