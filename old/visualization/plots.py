#!/usr/bin/env python3
"""
Clean Brian2 Visualization System
Basic plotting for network analysis
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

class NetworkVisualizer:
    """Clean visualization for Brian2 HRR network"""

    def __init__(self, figsize=(12, 8)):
        """Initialize visualizer"""
        self.figsize = figsize
        plt.style.use('default')

    def plot_trial_results(self, results, save_path=None, time_window_ms=300):
        """Plot comprehensive trial results in NEST style"""

        fig = plt.figure(figsize=self.figsize)
        gs = GridSpec(3, 2, figure=fig, height_ratios=[3, 1, 1], hspace=0.4, wspace=0.3)

        # NEST-style spike raster plot with letter symbols (much larger)
        ax1 = fig.add_subplot(gs[0, :])
        self._plot_nest_style_raster(ax1, results, time_window_ms)

        # Excitatory synapse weight histogram (shorter)
        ax2 = fig.add_subplot(gs[1, 0])
        self._plot_excitatory_weight_histogram(ax2, results)

        # Lateral inhibitory synapse weight histogram (shorter)
        ax3 = fig.add_subplot(gs[1, 1])
        self._plot_lateral_inhibitory_weight_histogram(ax3, results)

        # Title
        word = results.get('word', 'Unknown')
        total_spikes = results.get('total_spikes', 0)
        fig.suptitle(f'Brian2 HRR Network - Word: "{word}" - Total Spikes: {total_spikes}',
                    fontsize=14, fontweight='bold')

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"📊 Plot saved: {save_path}")

        return fig

    def _plot_nest_style_raster(self, ax, results, time_window_ms):
        """Plot NEST-style spike raster with letter symbols"""
        repr_spikes = results['repr_spikes']

        if len(repr_spikes.t) > 0:
            # Convert time to milliseconds for x-axis
            spike_times_ms = repr_spikes.t * 1000.0  # Brian2 uses seconds, convert to ms
            neuron_ids = repr_spikes.i

            # Map neuron IDs to letters (30 neurons per letter, 26 letters)
            letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
            neurons_per_letter = 30

            # Create letter symbols for each spike
            letter_symbols = []
            for neuron_id in neuron_ids:
                letter_idx = min(int(neuron_id // neurons_per_letter), 25)  # Cap at Z
                letter_symbols.append(letters[letter_idx])

            # Plot spikes with letter symbols
            unique_letters = set(letter_symbols)
            colors = plt.cm.tab20(np.linspace(0, 1, len(unique_letters)))

            for i, letter in enumerate(unique_letters):
                mask = np.array(letter_symbols) == letter
                if np.any(mask):
                    ax.scatter(spike_times_ms[mask], neuron_ids[mask],
                             marker=f'${letter}$', s=20, c=[colors[i]],
                             label=f'Letter {letter}')

        # Set axis properties for NEST-style display
        ax.set_xlabel('Time (ms)')
        ax.set_ylabel('Neuron Index')
        ax.set_title('Spike Raster (Letter-coded)')

        # Set time window if specified
        if time_window_ms and len(repr_spikes.t) > 0:
            ax.set_xlim(0, time_window_ms)

        ax.grid(True, alpha=0.3)

        # Add legend if there are spikes
        if len(repr_spikes.t) > 0:
            ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)

    def _plot_excitatory_weight_histogram(self, ax, results):
        """Plot histogram of excitatory synapse weights"""
        # Get forward connection weights (excitatory STDP-like)
        if 'forward_synapses' in results and hasattr(results['forward_synapses'], 'w'):
            weights = results['forward_synapses'].w[:]

            if len(weights) > 0:
                ax.hist(weights, bins=30, alpha=0.7, color='blue', edgecolor='black')
                ax.set_xlabel('Weight Value')
                ax.set_ylabel('Count')
                ax.set_title('Excitatory Synapse Weights')
                ax.grid(True, alpha=0.3)

                # Add statistics
                mean_weight = np.mean(weights)
                std_weight = np.std(weights)
                ax.axvline(mean_weight, color='red', linestyle='--',
                          label=f'μ={mean_weight:.3f}')
                ax.text(0.7, 0.9, f'μ={mean_weight:.3f}\nσ={std_weight:.3f}',
                       transform=ax.transAxes, fontsize=10,
                       bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
            else:
                ax.text(0.5, 0.5, 'No excitatory weights recorded',
                       transform=ax.transAxes, ha='center', va='center')
        else:
            ax.text(0.5, 0.5, 'No excitatory synapses found',
                   transform=ax.transAxes, ha='center', va='center')

    def _plot_lateral_inhibitory_weight_histogram(self, ax, results):
        """Plot histogram of lateral inhibitory synapse weights"""
        # Get lateral inhibitory connection weights (Vogels-like)
        if 'lateral_synapses' in results and hasattr(results['lateral_synapses'], 'w'):
            weights = results['lateral_synapses'].w[:]

            if len(weights) > 0:
                ax.hist(weights, bins=30, alpha=0.7, color='red', edgecolor='black')
                ax.set_xlabel('Weight Value')
                ax.set_ylabel('Count')
                ax.set_title('Lateral Inhibitory Synapse Weights')
                ax.grid(True, alpha=0.3)

                # Add statistics
                mean_weight = np.mean(weights)
                std_weight = np.std(weights)
                ax.axvline(mean_weight, color='blue', linestyle='--',
                          label=f'μ={mean_weight:.3f}')
                ax.text(0.7, 0.9, f'μ={mean_weight:.3f}\nσ={std_weight:.3f}',
                       transform=ax.transAxes, fontsize=10,
                       bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
            else:
                ax.text(0.5, 0.5, 'No lateral inhibitory weights recorded',
                       transform=ax.transAxes, ha='center', va='center')
        else:
            ax.text(0.5, 0.5, 'No lateral inhibitory synapses found',
                   transform=ax.transAxes, ha='center', va='center')

    def _plot_spike_raster(self, ax, results):
        """Plot spike raster"""
        repr_spikes = results['repr_spikes']
        inhib_spikes = results['inhib_spikes']

        # Plot representation neurons
        if len(repr_spikes.t) > 0:
            ax.plot(repr_spikes.t/1000, repr_spikes.i, '.b', markersize=1,
                   label=f'Representation ({len(repr_spikes.t)} spikes)')

        # Plot inhibitory neurons (offset)
        if len(inhib_spikes.t) > 0:
            offset = len(results['repr_spikes'].source)
            ax.plot(inhib_spikes.t/1000, inhib_spikes.i + offset, '.r', markersize=1,
                   label=f'Inhibitory ({len(inhib_spikes.t)} spikes)')

        ax.set_xlabel('Time (s)')
        ax.set_ylabel('Neuron Index')
        ax.set_title('Network Activity (Spike Raster)')
        ax.legend()
        ax.grid(True, alpha=0.3)

    def _plot_firing_rates(self, ax, results):
        """Plot population firing rates over time"""
        duration_ms = float(results['duration'])

        # Time bins for rate calculation
        bin_size = 50  # ms
        time_bins = np.arange(0, duration_ms, bin_size)

        if len(results['repr_spikes'].t) > 0:
            repr_times = results['repr_spikes'].t/1000  # Convert to seconds
            repr_counts, _ = np.histogram(repr_times, bins=time_bins/1000)
            repr_rates = repr_counts / (bin_size/1000) / len(results['repr_spikes'].source)
            ax.plot(time_bins[:-1]/1000, repr_rates, 'b-', label='Representation', linewidth=2)

        if len(results['inhib_spikes'].t) > 0:
            inhib_times = results['inhib_spikes'].t/1000
            inhib_counts, _ = np.histogram(inhib_times, bins=time_bins/1000)
            inhib_rates = inhib_counts / (bin_size/1000) / len(results['inhib_spikes'].source)
            ax.plot(time_bins[:-1]/1000, inhib_rates, 'r-', label='Inhibitory', linewidth=2)

        ax.set_xlabel('Time (s)')
        ax.set_ylabel('Firing Rate (Hz)')
        ax.set_title('Population Firing Rates')
        ax.legend()
        ax.grid(True, alpha=0.3)

    def _plot_weight_evolution(self, ax, results):
        """Plot weight evolution over time"""
        weights = results['weights']

        if weights.w.shape[1] > 0:
            # Plot sample of weight traces
            sample_size = min(20, weights.w.shape[0])
            sample_indices = np.random.choice(weights.w.shape[0], sample_size, replace=False)

            for i in sample_indices:
                ax.plot(weights.t/1000, weights.w[i], alpha=0.6, linewidth=1)

            ax.set_xlabel('Time (s)')
            ax.set_ylabel('Synaptic Weight')
            ax.set_title(f'Weight Evolution (Sample of {sample_size})')
            ax.grid(True, alpha=0.3)

            # Add weight statistics
            final_weights = weights.w[:, -1]
            ax.text(0.02, 0.98, f'Final: μ={np.mean(final_weights):.2f}, σ={np.std(final_weights):.2f}',
                   transform=ax.transAxes, verticalalignment='top',
                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        else:
            ax.text(0.5, 0.5, 'No weight data recorded\n(Network inactive)',
                   transform=ax.transAxes, ha='center', va='center',
                   fontsize=12, color='gray')
            ax.set_title('Weight Evolution')

    def _plot_network_stats(self, ax, results):
        """Plot network statistics"""
        # Calculate basic statistics
        duration_s = float(results['duration'] / 1000)
        repr_spikes = len(results['repr_spikes'].t)
        inhib_spikes = len(results['inhib_spikes'].t)
        total_spikes = repr_spikes + inhib_spikes

        repr_neurons = len(results['repr_spikes'].source)
        inhib_neurons = len(results['inhib_spikes'].source)

        repr_rate = repr_spikes / duration_s / repr_neurons if repr_neurons > 0 else 0
        inhib_rate = inhib_spikes / duration_s / inhib_neurons if inhib_neurons > 0 else 0

        # Create bar plot
        categories = ['Repr\nSpikes', 'Inhib\nSpikes', 'Repr Rate\n(Hz)', 'Inhib Rate\n(Hz)']
        values = [repr_spikes, inhib_spikes, repr_rate, inhib_rate]
        colors = ['blue', 'red', 'lightblue', 'lightcoral']

        bars = ax.bar(categories, values, color=colors, alpha=0.7)

        # Add value labels on bars
        for bar, value in zip(bars, values):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + height*0.01,
                   f'{value:.1f}', ha='center', va='bottom', fontweight='bold')

        ax.set_title('Network Statistics')
        ax.set_ylabel('Count / Rate')
        ax.grid(True, alpha=0.3, axis='y')

        # Add network info text
        info_text = f"""Network: {repr_neurons} repr + {inhib_neurons} inhib neurons
Duration: {duration_s:.1f}s
Activity: {'Active' if total_spikes > 0 else 'Silent'}"""

        ax.text(0.98, 0.98, info_text, transform=ax.transAxes,
               verticalalignment='top', horizontalalignment='right',
               bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.8),
               fontfamily='monospace', fontsize=9)

    def plot_weight_distribution(self, results, save_path=None):
        """Plot weight distribution analysis"""
        weights = results['weights']

        if weights.w.shape[1] == 0:
            print("⚠️  No weight data to plot")
            return None

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

        # Weight histogram
        final_weights = weights.w[:, -1]
        ax1.hist(final_weights, bins=30, alpha=0.7, color='blue', edgecolor='black')
        ax1.set_xlabel('Weight Value')
        ax1.set_ylabel('Count')
        ax1.set_title('Final Weight Distribution')
        ax1.grid(True, alpha=0.3)

        # Weight evolution statistics
        mean_weights = np.mean(weights.w, axis=0)
        std_weights = np.std(weights.w, axis=0)
        time = weights.t / 1000

        ax2.plot(time, mean_weights, 'b-', label='Mean', linewidth=2)
        ax2.fill_between(time, mean_weights - std_weights, mean_weights + std_weights,
                        alpha=0.3, color='blue', label='±1 STD')
        ax2.set_xlabel('Time (s)')
        ax2.set_ylabel('Weight Value')
        ax2.set_title('Weight Statistics Over Time')
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        fig.suptitle('Weight Analysis', fontweight='bold')

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"📊 Weight analysis saved: {save_path}")

        return fig

    def compare_trials(self, trial_results_list, save_path=None):
        """Compare multiple trial results"""
        if not trial_results_list:
            print("⚠️  No trial results to compare")
            return None

        fig, axes = plt.subplots(2, 2, figsize=self.figsize)

        # Total spikes per trial
        total_spikes = [r.get('total_spikes', 0) for r in trial_results_list]
        axes[0, 0].plot(total_spikes, 'o-', linewidth=2, markersize=6)
        axes[0, 0].set_xlabel('Trial')
        axes[0, 0].set_ylabel('Total Spikes')
        axes[0, 0].set_title('Total Spikes per Trial')
        axes[0, 0].grid(True, alpha=0.3)

        # Firing rates comparison
        repr_rates = []
        inhib_rates = []
        for r in trial_results_list:
            duration_s = float(r['duration'] / 1000)
            repr_spikes = len(r['repr_spikes'].t)
            inhib_spikes = len(r['inhib_spikes'].t)
            repr_neurons = len(r['repr_spikes'].source)
            inhib_neurons = len(r['inhib_spikes'].source)

            repr_rates.append(repr_spikes / duration_s / repr_neurons if repr_neurons > 0 else 0)
            inhib_rates.append(inhib_spikes / duration_s / inhib_neurons if inhib_neurons > 0 else 0)

        x = range(len(trial_results_list))
        axes[0, 1].plot(x, repr_rates, 'b-o', label='Representation', linewidth=2)
        axes[0, 1].plot(x, inhib_rates, 'r-o', label='Inhibitory', linewidth=2)
        axes[0, 1].set_xlabel('Trial')
        axes[0, 1].set_ylabel('Firing Rate (Hz)')
        axes[0, 1].set_title('Firing Rates per Trial')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)

        # Weight statistics over trials
        mean_final_weights = []
        for r in trial_results_list:
            if r['weights'].w.shape[1] > 0:
                final_weights = r['weights'].w[:, -1]
                mean_final_weights.append(np.mean(final_weights))
            else:
                mean_final_weights.append(0)

        axes[1, 0].plot(mean_final_weights, 'g-o', linewidth=2, markersize=6)
        axes[1, 0].set_xlabel('Trial')
        axes[1, 0].set_ylabel('Mean Final Weight')
        axes[1, 0].set_title('Weight Evolution Across Trials')
        axes[1, 0].grid(True, alpha=0.3)

        # Network activity summary
        active_trials = sum(1 for r in trial_results_list if r.get('total_spikes', 0) > 0)
        axes[1, 1].pie([active_trials, len(trial_results_list) - active_trials],
                      labels=['Active', 'Silent'], autopct='%1.1f%%',
                      colors=['lightgreen', 'lightcoral'])
        axes[1, 1].set_title('Trial Activity Summary')

        fig.suptitle(f'Trial Comparison ({len(trial_results_list)} trials)', fontweight='bold')

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"📊 Trial comparison saved: {save_path}")

        return fig