#!/usr/bin/env python3
"""
Interactive Control Panel for Brian2 HRR Network
Provides real-time parameter adjustment and diagnostic visualization
"""

import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.widgets import Slider, Button, TextBox, CheckButtons
import numpy as np
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from network.hrr_network import HRRNetwork
from utils.config import NetworkConfig
from nest_style_plotter import NestStylePlotter

class InteractiveNetworkController:
    """Interactive control panel for network parameter adjustment and visualization"""

    def __init__(self):
        """Initialize the interactive controller"""
        # Network setup
        self.network_config = NetworkConfig()
        self.network = None
        self.current_results = None

        # Parameters that can be adjusted
        self.params = {
            'lateral_inhibition': 0.001,
            'backward_weight': 0.1,
            'input_current': 0.8,
            'learning_rate': 0.01,
            'word': 'cat',
            'learning_enabled': True,
            'auto_reset': False
        }

        # Setup the GUI
        self._setup_figure()
        self._setup_controls()
        self._setup_plots()

        # Initialize NEST-style plotter
        self.nest_plotter = NestStylePlotter(self.fig, self.raster_ax, self.weight_ax, self.lateral_ax)

        # Initialize network
        self.reset_network()

    def _setup_figure(self):
        """Setup the matplotlib figure with control panel and plots"""
        self.fig = plt.figure(figsize=(16, 12))

        # Create main grid: controls on left, plots on right
        main_gs = gridspec.GridSpec(1, 2, figure=self.fig, width_ratios=[1, 3])

        # Control panel (left side)
        self.control_panel = self.fig.add_subplot(main_gs[0, 0])
        self.control_panel.set_title("Network Controls")
        self.control_panel.axis('off')

        # Plot area (right side) - only raster and histograms
        plot_gs = gridspec.GridSpecFromSubplotSpec(2, 2, main_gs[0, 1], height_ratios=[4, 1])

        # Main plots
        self.raster_ax = self.fig.add_subplot(plot_gs[0, :])
        self.weight_ax = self.fig.add_subplot(plot_gs[1, 0])
        self.lateral_ax = self.fig.add_subplot(plot_gs[1, 1])

    def _setup_controls(self):
        """Setup interactive control widgets"""
        # Position controls vertically
        y_positions = np.linspace(0.9, 0.1, 10)

        # Lateral inhibition slider - move slider right to make room for label
        lat_ax = plt.axes([0.12, y_positions[0], 0.12, 0.03])
        self.lat_slider = Slider(lat_ax, 'Lateral Inh', 0.0001, 0.01,
                                valinit=self.params['lateral_inhibition'],
                                valfmt='%.4f')
        self.lat_slider.on_changed(self._update_lateral_inhibition)

        # Backward weight slider
        back_ax = plt.axes([0.12, y_positions[1], 0.12, 0.03])
        self.back_slider = Slider(back_ax, 'Backward W', 0.01, 1.0,
                                 valinit=self.params['backward_weight'],
                                 valfmt='%.2f')
        self.back_slider.on_changed(self._update_backward_weight)

        # Input current slider
        input_ax = plt.axes([0.12, y_positions[2], 0.12, 0.03])
        self.input_slider = Slider(input_ax, 'Input I (nA)', 0.1, 2.0,
                                  valinit=self.params['input_current'],
                                  valfmt='%.1f')
        self.input_slider.on_changed(self._update_input_current)

        # Learning rate slider
        lr_ax = plt.axes([0.12, y_positions[3], 0.12, 0.03])
        self.lr_slider = Slider(lr_ax, 'Learning Rate', 0.0, 0.05,
                               valinit=self.params['learning_rate'],
                               valfmt='%.3f')
        self.lr_slider.on_changed(self._update_learning_rate)

        # Word input textbox
        word_ax = plt.axes([0.05, y_positions[4], 0.15, 0.03])
        self.word_textbox = TextBox(word_ax, 'Word: ', initial=self.params['word'])
        self.word_textbox.on_submit(self._update_word)

        # Control buttons
        run_ax = plt.axes([0.05, y_positions[5], 0.07, 0.03])
        self.run_button = Button(run_ax, 'Run Trial')
        self.run_button.on_clicked(self._run_trial)

        reset_ax = plt.axes([0.13, y_positions[5], 0.07, 0.03])
        self.reset_button = Button(reset_ax, 'Reset Net')
        self.reset_button.on_clicked(self._reset_network)

        # Checkboxes for options
        check_ax = plt.axes([0.05, y_positions[6], 0.15, 0.06])
        self.checkboxes = CheckButtons(check_ax,
                                      ['Learning', 'Auto Reset'],
                                      [self.params['learning_enabled'],
                                       self.params['auto_reset']])
        self.checkboxes.on_clicked(self._toggle_options)

        # Analysis buttons
        analyze_ax = plt.axes([0.05, y_positions[7], 0.15, 0.03])
        self.analyze_button = Button(analyze_ax, 'Analyze Cross-Activation')
        self.analyze_button.on_clicked(self._analyze_cross_activation)

        # Status text area
        self.status_text = self.fig.text(0.05, y_positions[8],
                                        "Status: Ready\nSpikes: 0\nTrials: 0",
                                        fontsize=10, verticalalignment='top',
                                        bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray"))

    def _setup_plots(self):
        """Setup the plot areas"""
        # Raster plot
        self.raster_ax.set_title("Spike Raster (Letter-coded)")
        self.raster_ax.set_xlabel("Time (ms)")
        self.raster_ax.set_ylabel("Neuron Index")

        # Weight histograms
        self.weight_ax.set_title("Excitatory Weights")
        self.weight_ax.set_xlabel("Weight Value")
        self.weight_ax.set_ylabel("Count")

        self.lateral_ax.set_title("Lateral Inhibitory Weights")
        self.lateral_ax.set_xlabel("Weight Value")
        self.lateral_ax.set_ylabel("Count")

    def reset_network(self):
        """Reset the network to initial state"""
        print("🔄 Resetting network...")

        # Create new network with current parameters
        config_dict = self.network_config.to_brian2_dict()
        config_dict['eta_forward'] = self.params['learning_rate']
        config_dict['eta_backward'] = self.params['learning_rate']

        self.network = HRRNetwork(config_dict)

        # Apply current parameter settings
        self._apply_parameters()

        # Clear trial data
        self.trial_data = {'trials': [], 'repr_spikes': [], 'inhib_spikes': []}

        # Update status
        self._update_status("Network reset", 0, len(self.trial_data['trials']))

        # Clear plots
        self._clear_plots()

    def _apply_parameters(self):
        """Apply current parameter settings to the network"""
        if self.network is None:
            return

        # Update lateral inhibition
        self.network.lateral_inhibitory_synapses.w = self.params['lateral_inhibition']

        # Update backward weights
        for syn in [self.network.backward_synapses]:
            syn.w = f"rand() * {self.params['backward_weight']}"

        # Learning rates will be applied on next network creation

        print(f"📊 Applied parameters: lat_inh={self.params['lateral_inhibition']:.4f}, "
              f"back_w={self.params['backward_weight']:.2f}, "
              f"input_i={self.params['input_current']:.1f}nA")

    def run_trial(self, word=None):
        """Run a single trial with current parameters"""
        if self.network is None:
            self.reset_network()

        word = word or self.params['word']

        try:
            # Run simulation
            results = self.network.run_simulation(duration=300, word=word)
            self.current_results = results

            # Store trial data
            trial_num = len(self.trial_data['trials']) + 1
            self.trial_data['trials'].append(trial_num)
            self.trial_data['repr_spikes'].append(len(results['repr_spikes'].t))
            self.trial_data['inhib_spikes'].append(len(results['inhib_spikes'].t))

            # Update plots
            self._update_plots()

            # Update status
            total_spikes = len(results['repr_spikes'].t) + len(results['inhib_spikes'].t)
            self._update_status(f"Trial completed: '{word}'", total_spikes, trial_num)

            # Auto reset if enabled
            if self.params['auto_reset']:
                self.reset_network()

        except Exception as e:
            self._update_status(f"Error: {str(e)}", 0, len(self.trial_data['trials']))
            print(f"❌ Trial failed: {e}")

    def _update_plots(self):
        """Update all plots with current results - NEST style"""
        if self.current_results is None:
            print("❌ _update_plots called but current_results is None")
            return

        print(f"🔄 _update_plots called with {len(self.current_results['repr_spikes'].t)} repr spikes")

        # Use NEST-style plotting - each method handles its own clear/draw cycle
        self._plot_raster()
        self._plot_weights()

        # No need for additional fig.canvas.draw() - each plotter handles this

    def _plot_raster(self):
        """Plot spike raster using NEST-style approach"""
        if self.current_results is None:
            return

        # Use NEST-style plotter - simple and working!
        self.nest_plotter.plot_brian2_spikes(self.current_results)

    def _plot_weights(self):
        """Plot weight histograms using NEST-style approach"""
        if self.network is None:
            return

        # Use NEST-style plotter - simple and working!
        self.nest_plotter.plot_weight_histograms(self.network)

    def _plot_statistics(self):
        """Plot trial statistics"""
        if not self.trial_data['trials']:
            return

        trials = self.trial_data['trials']
        repr_spikes = self.trial_data['repr_spikes']
        inhib_spikes = self.trial_data['inhib_spikes']

        self.stats_ax.plot(trials, repr_spikes, 'b-o', label='Representation')
        self.stats_ax.plot(trials, inhib_spikes, 'r-o', label='Inhibitory')
        self.stats_ax.legend()
        self.stats_ax.grid(True)

    def _clear_plots(self):
        """Clear all plots using NEST-style approach"""
        # Simple clear - NEST style
        self.raster_ax.clear()
        self.weight_ax.clear()
        self.lateral_ax.clear()
        self._setup_plots()
        self.fig.canvas.draw()

    def _update_status(self, message, spikes, trials):
        """Update status display"""
        status_text = f"Status: {message}\nSpikes: {spikes}\nTrials: {trials}"
        self.status_text.set_text(status_text)

    # Event handlers for controls
    def _update_lateral_inhibition(self, val):
        self.params['lateral_inhibition'] = val
        self._apply_parameters()

    def _update_backward_weight(self, val):
        self.params['backward_weight'] = val
        self._apply_parameters()

    def _update_input_current(self, val):
        self.params['input_current'] = val

    def _update_learning_rate(self, val):
        self.params['learning_rate'] = val

    def _update_word(self, text):
        self.params['word'] = text.strip().lower()

    def _run_trial(self, event):
        self.run_trial()

    def _reset_network(self, event):
        self.reset_network()

    def _toggle_options(self, label):
        if label == 'Learning':
            self.params['learning_enabled'] = not self.params['learning_enabled']
        elif label == 'Auto Reset':
            self.params['auto_reset'] = not self.params['auto_reset']

    def _delayed_redraw(self):
        """Handle delayed redraw after button events complete"""
        try:
            self.fig.canvas.draw()
        except:
            pass

    def _analyze_cross_activation(self, event):
        """Analyze cross-letter activation patterns"""
        if self.current_results is None:
            self._update_status("No data to analyze", 0, len(self.trial_data['trials']))
            return

        # Create detailed analysis window
        self._create_analysis_window()

    def _create_analysis_window(self):
        """Create separate window for detailed analysis"""
        analysis_fig, axes = plt.subplots(2, 2, figsize=(12, 8))
        analysis_fig.suptitle(f"Cross-Activation Analysis: '{self.params['word']}'")

        # Analyze which letters are active
        results = self.current_results
        spike_times_ms = results['repr_spikes'].t * 1000.0
        neuron_ids = results['repr_spikes'].i

        # Count spikes per letter
        letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        neurons_per_letter = 30
        letter_counts = {}

        for i, letter in enumerate(letters):
            letter_start = i * neurons_per_letter
            letter_end = letter_start + neurons_per_letter
            letter_mask = (neuron_ids >= letter_start) & (neuron_ids < letter_end)
            letter_counts[letter] = np.sum(letter_mask)

        # Plot letter activation summary
        ax = axes[0, 0]
        active_letters = [l for l, c in letter_counts.items() if c > 0]
        active_counts = [letter_counts[l] for l in active_letters]

        ax.bar(active_letters, active_counts)
        ax.set_title("Spikes per Letter")
        ax.set_ylabel("Spike Count")

        # Highlight expected vs unexpected
        expected_letters = list(self.params['word'].upper())
        for i, letter in enumerate(active_letters):
            color = 'green' if letter in expected_letters else 'red'
            ax.get_children()[i].set_color(color)

        # Plot temporal activation pattern
        ax = axes[0, 1]
        for letter in active_letters:
            i = ord(letter) - ord('A')
            letter_start = i * neurons_per_letter
            letter_end = letter_start + neurons_per_letter
            letter_mask = (neuron_ids >= letter_start) & (neuron_ids < letter_end)
            if np.any(letter_mask):
                letter_times = spike_times_ms[letter_mask]
                ax.hist(letter_times, bins=20, alpha=0.6, label=letter)

        ax.set_title("Temporal Distribution")
        ax.set_xlabel("Time (ms)")
        ax.set_ylabel("Spike Count")
        ax.legend()

        # Network connectivity analysis
        ax = axes[1, 0]
        # Plot forward synapse connectivity matrix (sample)
        if hasattr(self.network, 'main_forward_synapses'):
            # Sample connectivity for visualization
            sample_size = min(100, len(self.network.main_forward_synapses.i))
            sample_indices = np.random.choice(len(self.network.main_forward_synapses.i),
                                            sample_size, replace=False)

            pre_neurons = self.network.main_forward_synapses.i[sample_indices]
            post_neurons = self.network.main_forward_synapses.j[sample_indices]
            weights = self.network.main_forward_synapses.w[sample_indices]

            scatter = ax.scatter(pre_neurons, post_neurons, c=weights, cmap='viridis', alpha=0.6)
            ax.set_title("Forward Connectivity (Sample)")
            ax.set_xlabel("Pre-synaptic Neuron")
            ax.set_ylabel("Post-synaptic Neuron")
            plt.colorbar(scatter, ax=ax, label="Weight")

        # Summary statistics
        ax = axes[1, 1]
        ax.text(0.1, 0.9, f"Word: {self.params['word']}", transform=ax.transAxes)
        ax.text(0.1, 0.8, f"Expected letters: {expected_letters}", transform=ax.transAxes)
        ax.text(0.1, 0.7, f"Active letters: {active_letters}", transform=ax.transAxes)
        ax.text(0.1, 0.6, f"Unexpected: {[l for l in active_letters if l not in expected_letters]}",
                transform=ax.transAxes)
        ax.text(0.1, 0.5, f"Total spikes: {len(spike_times_ms)}", transform=ax.transAxes)
        ax.text(0.1, 0.4, f"Lateral inh: {self.params['lateral_inhibition']:.4f}", transform=ax.transAxes)
        ax.text(0.1, 0.3, f"Learning rate: {self.params['learning_rate']:.3f}", transform=ax.transAxes)
        ax.set_title("Analysis Summary")
        ax.axis('off')

        plt.tight_layout()
        plt.show()

    def show(self):
        """Display the interactive control panel"""
        plt.tight_layout()
        plt.show()

def launch_interactive_controller():
    """Launch the interactive network controller"""
    print("🎮 Launching Interactive Network Controller...")
    controller = InteractiveNetworkController()
    controller.show()
    return controller

if __name__ == "__main__":
    launch_interactive_controller()