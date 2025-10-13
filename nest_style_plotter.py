#!/usr/bin/env python3
"""
NEST-style plotter adapted for Brian2 data
Direct copy of working NEST plotting approach
"""

import matplotlib.pyplot as plt
import numpy as np

class NestStylePlotter:
    def __init__(self, fig, raster_ax, weight_ax=None, lateral_ax=None):
        self.fig = fig
        self.raster_ax = raster_ax
        self.weight_ax = weight_ax
        self.lateral_ax = lateral_ax

    def plot_brian2_spikes(self, brian2_results):
        """Plot Brian2 spike data using NEST style - simple and working"""

        print(f"🎯 plot_brian2_spikes called at matplotlib backend: {plt.get_backend()}")

        # Clear and start fresh (exactly like NEST)
        self.raster_ax.clear()
        print(f"🧹 Cleared raster plot axis")

        # Convert Brian2 data to NEST-style format
        spike_times_ms = brian2_results['repr_spikes'].t * 1000.0  # Convert to ms
        neuron_ids = brian2_results['repr_spikes'].i

        print(f"🔍 NEST-style plotting: {len(spike_times_ms)} spikes")
        if len(spike_times_ms) > 0:
            print(f"   📊 Spike time range: {np.min(spike_times_ms):.1f} - {np.max(spike_times_ms):.1f}ms")
            print(f"   🔍 First few spike times: {spike_times_ms[:5]}")
            print(f"   🔍 Last few spike times: {spike_times_ms[-5:]}")

        if len(spike_times_ms) == 0:
            self.raster_ax.text(0.5, 0.5, "No spikes detected",
                        ha='center', va='center', transform=self.raster_ax.transAxes)
            self.raster_ax.set_xlim(0, 300)
            self.raster_ax.set_ylim(0, 780)
            return

        # Plot each spike as a letter symbol with color coding (NEST + Brian2 approach)
        letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        colors = plt.cm.tab20(np.linspace(0, 1, 26))
        neurons_per_letter = 30

        plot_count = 0
        for time, neuron_id in zip(spike_times_ms, neuron_ids):
            # Determine letter from neuron ID
            letter_index = neuron_id // neurons_per_letter
            if letter_index < 26:  # Valid letter
                letter = letters[letter_index]
                color = colors[letter_index]

                # Plot letter symbol at spike time and neuron position with color
                self.raster_ax.text(time, neuron_id, letter,
                           ha='center', va='center',
                           fontsize=8, color=color)
                plot_count += 1

        print(f"🔍 Plotted {plot_count} letter symbols")

        # Set axis properties (NEST style)
        # Set viewing window to show most recent activity (600ms window)
        if len(spike_times_ms) > 0:
            latest_time = np.max(spike_times_ms)
            window_size = 600  # 600ms window
            view_start = max(0, latest_time - window_size)
            view_end = latest_time + 50  # 50ms padding
            self.raster_ax.set_xlim(view_start, view_end)
            self.raster_ax.set_title(f'Spike Raster (Letter-coded) - Latest: {latest_time:.0f}ms')

            # Set y-axis to show only active neurons with padding
            active_neurons = np.unique(neuron_ids)
            if len(active_neurons) > 0:
                min_neuron = np.min(active_neurons)
                max_neuron = np.max(active_neurons)
                y_padding = max(10, (max_neuron - min_neuron) * 0.1)  # 10% padding or minimum 10 neurons
                self.raster_ax.set_ylim(min_neuron - y_padding, max_neuron + y_padding)
                print(f"🔍 Y-axis range: {min_neuron - y_padding:.0f} - {max_neuron + y_padding:.0f} (active: {min_neuron}-{max_neuron})")
            else:
                self.raster_ax.set_ylim(0, 50)  # Default small range if no active neurons
        else:
            self.raster_ax.set_xlim(0, 300)
            self.raster_ax.set_ylim(0, 50)  # Smaller default range when no spikes
            self.raster_ax.set_title('Spike Raster (Letter-coded)')

        self.raster_ax.set_xlabel('Time (ms)')
        self.raster_ax.set_ylabel('Neuron Index')

        # Draw immediately (NEST style)
        self.fig.canvas.draw()

        return plot_count

    def plot_weight_histograms(self, network):
        """Plot weight histograms using NEST style - simple and working"""
        if self.weight_ax is None or self.lateral_ax is None or network is None:
            return

        # Clear and start fresh (exactly like NEST)
        self.weight_ax.clear()
        self.lateral_ax.clear()

        print(f"🔍 NEST-style weight plotting")

        # Excitatory weights histogram
        if hasattr(network, 'main_forward_synapses'):
            weights = network.main_forward_synapses.w[:]
            self.weight_ax.hist(weights, bins=50, alpha=0.7, color='blue')
            self.weight_ax.axvline(np.mean(weights), color='red', linestyle='--',
                                  label=f'μ={np.mean(weights):.3f}')
            self.weight_ax.legend()
            self.weight_ax.set_xlabel('Excitatory Synapse Weights')
            self.weight_ax.set_ylabel('Count')
            self.weight_ax.set_title('Excitatory Weight Distribution')

        # Lateral inhibitory weights histogram
        if hasattr(network, 'lateral_inhibitory_synapses'):
            lat_weights = network.lateral_inhibitory_synapses.w[:]
            self.lateral_ax.hist(lat_weights, bins=50, alpha=0.7, color='red')
            self.lateral_ax.axvline(np.mean(lat_weights), color='blue', linestyle='--',
                                   label=f'μ={np.mean(lat_weights):.4f}')
            self.lateral_ax.legend()
            self.lateral_ax.set_xlabel('Lateral Inhibitory Synapse Weights')
            self.lateral_ax.set_ylabel('Count')
            self.lateral_ax.set_title('Lateral Inhibitory Weight Distribution')

        # Draw immediately (NEST style)
        self.fig.canvas.draw()

        print(f"🔍 Plotted weight histograms")