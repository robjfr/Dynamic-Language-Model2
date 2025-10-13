"""
NEST-style GUI adapted for Brian2 data
Direct copy of working NEST visualization approach
"""

import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.cm as cm
from matplotlib.widgets import Slider, Button
import numpy as np


class NestStyleGUI:
    """Main GUI coordinator class - adapted from working NEST version"""

    def __init__(self, brian2_data_adapter):
        self.data_adapter = brian2_data_adapter

        # GUI state
        self.fig = None
        self.axes = {}

        # Scrolling parameters (from NEST config)
        self.max_neurons_display = 780  # All neurons visible
        self.time_window_size = 300.0   # 300ms window
        self.current_time_start = 0.0
        self.current_neuron_start = 0
        self.total_time_span = 300.0
        self.total_neurons = 780

        # Navigation state
        self.current_spike_data = None
        self.navigation_widgets = {}
        self.time_range = [0, 300]  # Default time range

        # Synapse display state (set by control panel)
        self.show_synapses = False
        self.synapse_threshold = 1.0  # pA
        self.show_inhibitory_holes = False
        self.inhibitory_hole_threshold = 0.003  # Threshold for weak lateral inhibition (holes)
        self.inhibitory_time_window = 50.0  # ms window for temporal analysis
        self.auto_follow_latest = True

        # Setup the visualization
        self.setup_visualization()

    def setup_visualization(self):
        """Setup the complete interactive visualization"""
        print("🔍 Setting up NEST-style visualization for Brian2...")

        try:
            # Create main figure (same size as working NEST version)
            print("🔍 Creating main figure...")
            self.fig = plt.figure(figsize=(14, 9))
            self.fig.suptitle('Brian2 HRR Network - NEST-style Visualization', fontsize=14)

            # Create layout
            print("🔍 Creating layout...")
            self._create_layout()

            # Setup color mappings
            print("🔍 Setting up color mappings...")
            self._setup_color_mappings()

            # Setup navigation controls
            print("🔍 Setting up navigation controls...")
            self._setup_navigation_controls()

            print("✅ NEST-style visualization setup complete")

        except Exception as e:
            print(f"❌ Visualization setup failed: {e}")
            import traceback
            traceback.print_exc()
            raise

    def _setup_navigation_controls(self):
        """Setup time navigation controls for raster plot"""
        try:
            # Position slider for time navigation
            ax_time_slider = plt.axes([0.15, 0.15, 0.5, 0.03])
            self.navigation_widgets['time_slider'] = Slider(
                ax_time_slider, 'Time Start (ms)',
                0, 1000,  # Will be updated based on actual data
                valinit=self.current_time_start,
                valfmt='%.0f'
            )
            self.navigation_widgets['time_slider'].on_changed(self._on_time_slider_changed)

            # Left arrow button
            ax_left = plt.axes([0.05, 0.15, 0.04, 0.03])
            self.navigation_widgets['left_button'] = Button(ax_left, '◀')
            self.navigation_widgets['left_button'].on_clicked(self._on_left_button)

            # Right arrow button
            ax_right = plt.axes([0.70, 0.15, 0.04, 0.03])
            self.navigation_widgets['right_button'] = Button(ax_right, '▶')
            self.navigation_widgets['right_button'].on_clicked(self._on_right_button)

            # Fast left button
            ax_fast_left = plt.axes([0.05, 0.10, 0.04, 0.03])
            self.navigation_widgets['fast_left_button'] = Button(ax_fast_left, '◀◀')
            self.navigation_widgets['fast_left_button'].on_clicked(self._on_fast_left_button)

            # Fast right button
            ax_fast_right = plt.axes([0.70, 0.10, 0.04, 0.03])
            self.navigation_widgets['fast_right_button'] = Button(ax_fast_right, '▶▶')
            self.navigation_widgets['fast_right_button'].on_clicked(self._on_fast_right_button)

            # Reset to latest button
            ax_reset = plt.axes([0.75, 0.15, 0.06, 0.03])
            self.navigation_widgets['reset_button'] = Button(ax_reset, 'Latest')
            self.navigation_widgets['reset_button'].on_clicked(self._on_reset_to_latest)

            print("✅ Navigation controls setup complete")

        except Exception as e:
            print(f"❌ Navigation controls setup failed: {e}")
            import traceback
            traceback.print_exc()

    def _on_time_slider_changed(self, val):
        """Handle time slider changes"""
        self.current_time_start = val
        self._update_raster_view()

    def _on_left_button(self, event):
        """Move left by 50ms"""
        self.current_time_start = max(0, self.current_time_start - 50)
        self.navigation_widgets['time_slider'].set_val(self.current_time_start)
        self._update_raster_view()

    def _on_right_button(self, event):
        """Move right by 50ms"""
        max_time = max(0, self.total_time_span - self.time_window_size)
        self.current_time_start = min(max_time, self.current_time_start + 50)
        self.navigation_widgets['time_slider'].set_val(self.current_time_start)
        self._update_raster_view()

    def _on_fast_left_button(self, event):
        """Move left by 200ms"""
        self.current_time_start = max(0, self.current_time_start - 200)
        self.navigation_widgets['time_slider'].set_val(self.current_time_start)
        self._update_raster_view()

    def _on_fast_right_button(self, event):
        """Move right by 200ms"""
        max_time = max(0, self.total_time_span - self.time_window_size)
        self.current_time_start = min(max_time, self.current_time_start + 200)
        self.navigation_widgets['time_slider'].set_val(self.current_time_start)
        self._update_raster_view()

    def _on_reset_to_latest(self, event):
        """Reset to show the latest spikes"""
        if self.current_spike_data is not None:
            spike_times = self.current_spike_data['spike_times']
            if len(spike_times) > 0:
                latest_time = np.max(spike_times)
                self.current_time_start = max(0, latest_time - self.time_window_size)
                self.navigation_widgets['time_slider'].set_val(self.current_time_start)
                self._update_raster_view()

    def _update_raster_view(self):
        """Update only the raster plot view without changing data"""
        if self.current_spike_data is None:
            return

        ax = self.axes['raster']
        spike_times = self.current_spike_data['spike_times']
        neuron_ids = self.current_spike_data['neuron_ids']

        # Update time window
        view_start = self.current_time_start
        view_end = self.current_time_start + self.time_window_size

        ax.set_xlim(view_start, view_end)
        ax.set_title(f'Spike Raster (Letter-coded) - Window: {view_start:.0f}-{view_end:.0f}ms')

        # Update the figure
        self.fig.canvas.draw_idle()

        print(f"🔍 Time window updated: {view_start:.0f}ms - {view_end:.0f}ms")

    def _draw_synapses(self, ax, spike_times, neuron_ids, neuron_to_y):
        """Draw synapses between spiking neurons above threshold using compact mapping"""
        print(f"🔍 _draw_synapses called: show_synapses={self.show_synapses}, threshold={self.synapse_threshold:.1f}pA")

        try:
            # Get current data adapter reference
            if not hasattr(self, '_data_adapter_ref'):
                print("⚠️ No data adapter reference")
                return

            network = self._data_adapter_ref.network
            if not network:
                print("⚠️ No network in data adapter")
                return

            if not hasattr(network, 'main_forward_synapses'):
                print("⚠️ No main_forward_synapses in network")
                return

            # Get synaptic connections and weights
            synapses = network.main_forward_synapses
            pre_neurons = synapses.i[:]
            post_neurons = synapses.j[:]
            weights = synapses.w[:] * 1000.0  # Convert to pA

            print(f"🔍 Total synapses: {len(pre_neurons)}")
            print(f"🔍 Weight range: {np.min(weights):.2f} - {np.max(weights):.2f} pA")

            # Find neurons that spiked in current time window
            current_view_start = ax.get_xlim()[0]
            current_view_end = ax.get_xlim()[1]

            # Neurons that spiked in current window
            window_mask = (spike_times >= current_view_start) & (spike_times <= current_view_end)
            spiking_neurons = set(neuron_ids[window_mask])

            print(f"🔍 Spiking neurons in window: {len(spiking_neurons)}")
            print(f"🔍 Time window: {current_view_start:.0f} - {current_view_end:.0f} ms")

            # Detailed connectivity analysis
            if len(spiking_neurons) > 0:
                spiking_list = list(spiking_neurons)
                print(f"🔍 Spiking neuron range: {min(spiking_list)} - {max(spiking_list)}")

                # DEBUG: Show actual spiking neurons to verify detection
                spiking_sorted = sorted(spiking_list)
                print(f"🔍 First 10 spiking neurons: {spiking_sorted[:10]}")
                print(f"🔍 Last 10 spiking neurons: {spiking_sorted[-10:]}")

                # Count spikes by neuron type
                repr_spiking = [n for n in spiking_list if n < 780]
                inhib_spiking = [n for n in spiking_list if n >= 780]
                print(f"🔍 Representation neurons spiking: {len(repr_spiking)} (neurons 0-779)")
                print(f"🔍 Inhibitory neurons spiking: {len(inhib_spiking)} (neurons 780+)")

                if len(repr_spiking) > 0:
                    print(f"🔍 Repr neuron range: {min(repr_spiking)} - {max(repr_spiking)}")

                # Check all connections between any spiking neurons (not just both spiking)
                any_spiking_mask = (
                    np.isin(pre_neurons, spiking_list) |
                    np.isin(post_neurons, spiking_list)
                )
                any_spiking_count = np.sum(any_spiking_mask)
                print(f"🔍 Connections involving any spiking neuron: {any_spiking_count}")

                # Check connections where both are spiking
                both_spiking_mask = (
                    np.isin(pre_neurons, spiking_list) &
                    np.isin(post_neurons, spiking_list)
                )
                both_spiking_count = np.sum(both_spiking_mask)
                print(f"🔍 Connections where both neurons spiking: {both_spiking_count}")

                # DEBUG: Check if we're missing connections within representation neurons
                if len(repr_spiking) > 1:
                    repr_both_mask = (
                        np.isin(pre_neurons, repr_spiking) &
                        np.isin(post_neurons, repr_spiking)
                    )
                    repr_both_count = np.sum(repr_both_mask)
                    print(f"🔍 Connections between representation neurons only: {repr_both_count}")

                if both_spiking_count > 0:
                    both_weights = weights[both_spiking_mask]
                    print(f"🔍 Weight distribution (both spiking): min={np.min(both_weights):.2f}, mean={np.mean(both_weights):.2f}, max={np.max(both_weights):.2f} pA")
                    print(f"🔍 Raw weight values (first 10): {both_weights[:10]}")
                    print(f"🔍 Weight > 0.0: {np.sum(both_weights > 0.0)}, Weight >= 0.1: {np.sum(both_weights >= 0.1)}")
                    print(f"🔍 Threshold value: {self.synapse_threshold}, type: {type(self.synapse_threshold)}")
                    print(f"🔍 Weight >= threshold: {np.sum(both_weights >= self.synapse_threshold)}")
                    print(f"🔍 Weight >= 0.0: {np.sum(both_weights >= 0.0)}")

                    # Count by weight ranges
                    weight_ranges = [(0, 0.1), (0.1, 1.0), (1.0, 5.0), (5.0, 20.0), (20.0, float('inf'))]
                    for w_min, w_max in weight_ranges:
                        count = np.sum((both_weights >= w_min) & (both_weights < w_max))
                        print(f"🔍   Weights {w_min}-{w_max} pA: {count} connections")

            # Filter synapses: both pre and post must be spiking, weight above threshold
            # Temporarily use -0.01 to show all connections while debugging weight reporting
            effective_threshold = -0.01 if self.synapse_threshold <= 0.0 else self.synapse_threshold
            synapse_mask = (
                np.isin(pre_neurons, list(spiking_neurons)) &
                np.isin(post_neurons, list(spiking_neurons)) &
                (weights >= effective_threshold)
            )

            valid_synapses = np.sum(synapse_mask)
            print(f"🔍 Valid synapses to draw: {valid_synapses}")

            if valid_synapses > 0:
                # Get connections to draw
                draw_pre = pre_neurons[synapse_mask]
                draw_post = post_neurons[synapse_mask]
                draw_weights = weights[synapse_mask]

                # Draw lines between connected neurons at their spike times
                drawn_count = 0
                for pre, post, weight in zip(draw_pre, draw_post, draw_weights):
                    if pre != post:  # Avoid self-connections
                        # Find spike times for pre and post neurons in current window
                        pre_spikes_mask = (neuron_ids == pre) & window_mask
                        post_spikes_mask = (neuron_ids == post) & window_mask

                        pre_spike_times = spike_times[pre_spikes_mask]
                        post_spike_times = spike_times[post_spikes_mask]

                        if len(pre_spike_times) > 0 and len(post_spike_times) > 0:
                            # Calculate line properties based on weight
                            alpha = min(0.8, max(0.3, weight / 10.0))  # Ensure visible alpha
                            linewidth = min(2.0, max(0.5, weight / 10.0))  # Ensure visible thickness

                            # Draw line from pre-synaptic spike to post-synaptic spike
                            # Use first spike of each neuron for simplicity
                            pre_time = pre_spike_times[0]
                            post_time = post_spike_times[0]

                            # Map neuron IDs to compact y-positions
                            pre_y = neuron_to_y.get(pre, pre)  # Fallback to original ID if not mapped
                            post_y = neuron_to_y.get(post, post)  # Fallback to original ID if not mapped

                            ax.plot([pre_time, post_time], [pre_y, post_y],
                                   color='gray', alpha=alpha, linewidth=linewidth,
                                   zorder=1)  # Above background, below spikes
                            drawn_count += 1

                print(f"🔗 Drew {drawn_count} synapses above {self.synapse_threshold:.1f}pA threshold")
            else:
                print("🔗 No synapses to draw (none meet criteria)")

        except Exception as e:
            print(f"⚠️ Error drawing synapses: {e}")
            import traceback
            traceback.print_exc()

    def _draw_inhibitory_holes(self, ax, spike_times, neuron_ids, neuron_to_y):
        """Draw lateral inhibitory synapses that are weaker than threshold (holes in lateral inhibition)
        Adapted from NEST code to Brian2 network
        """
        print(f"🔍 _draw_inhibitory_holes called: threshold={self.inhibitory_hole_threshold:.3f}")

        try:
            # Get current data adapter reference
            if not hasattr(self, '_data_adapter_ref'):
                print("⚠️ No data adapter reference for inhibitory holes")
                return

            network = self._data_adapter_ref.network
            if not network:
                print("⚠️ No network in data adapter for inhibitory holes")
                return

            if not hasattr(network, 'lateral_inhibitory_synapses'):
                print("⚠️ No lateral_inhibitory_synapses in network")
                return

            # Get lateral inhibitory connections and weights
            synapses = network.lateral_inhibitory_synapses
            pre_neurons = synapses.i[:]
            post_neurons = synapses.j[:]
            weights = synapses.w[:]  # Already in correct units

            print(f"🔍 Total lateral inhibitory synapses: {len(pre_neurons)}")
            print(f"🔍 Lateral weight range: {np.min(weights):.6f} - {np.max(weights):.6f}")

            # Find weak lateral connections (above threshold = weaker inhibition = "holes")
            weak_mask = weights > self.inhibitory_hole_threshold
            weak_pre = pre_neurons[weak_mask]
            weak_post = post_neurons[weak_mask]
            weak_weights = weights[weak_mask]

            print(f"🔍 Found {len(weak_pre)} weak lateral connections (holes) above {self.inhibitory_hole_threshold:.3f}")

            if len(weak_pre) == 0:
                print("🔍 No weak lateral connections to display")
                return

            # Get current time window
            current_view_start = ax.get_xlim()[0]
            current_view_end = ax.get_xlim()[1]

            # Find neurons that spiked in current window
            window_mask = (spike_times >= current_view_start) & (spike_times <= current_view_end)
            spiking_neurons = set(neuron_ids[window_mask])

            # Only consider representation neurons (0-779) for lateral connections
            repr_spiking = {n for n in spiking_neurons if n < 780}

            print(f"🔍 Representation neurons spiking in window: {len(repr_spiking)}")

            if len(repr_spiking) == 0:
                print("🔍 No representation neurons spiking in window")
                return

            # Create mapping of weak lateral connections between spiking neurons
            weak_connections = {}
            for pre, post, weight in zip(weak_pre, weak_post, weak_weights):
                if pre in repr_spiking and post in repr_spiking and pre != post:
                    if pre not in weak_connections:
                        weak_connections[pre] = []
                    weak_connections[pre].append((post, weight))

            print(f"🔍 Weak connections between spiking neurons: {sum(len(v) for v in weak_connections.values())}")

            # Draw weak lateral connections in red to highlight "holes" in inhibition
            drawn_count = 0
            for pre_neuron, connections in weak_connections.items():
                if pre_neuron not in neuron_to_y:
                    continue

                # Find spike times for pre neuron
                pre_spikes_mask = (neuron_ids == pre_neuron) & window_mask
                pre_spike_times = spike_times[pre_spikes_mask]

                if len(pre_spike_times) == 0:
                    continue

                pre_time = pre_spike_times[0]  # Use first spike
                pre_y = neuron_to_y[pre_neuron]

                # Limit connections per neuron to avoid clutter
                for post_neuron, weight in connections[:3]:  # Max 3 connections per neuron
                    if post_neuron not in neuron_to_y:
                        continue

                    # Find spike times for post neuron
                    post_spikes_mask = (neuron_ids == post_neuron) & window_mask
                    post_spike_times = spike_times[post_spikes_mask]

                    if len(post_spike_times) == 0:
                        continue

                    post_time = post_spike_times[0]  # Use first spike
                    post_y = neuron_to_y[post_neuron]

                    # Check if spikes are within temporal window for interaction
                    time_diff = abs(post_time - pre_time)
                    if time_diff <= self.inhibitory_time_window:
                        # Draw weak inhibitory connection in red (indicating "hole" in inhibition)
                        alpha = min(0.7, max(0.2, weight / (self.inhibitory_hole_threshold * 3)))
                        linewidth = 1.0

                        ax.plot([pre_time, post_time], [pre_y, post_y],
                               color='red', alpha=alpha, linewidth=linewidth,
                               linestyle='--',  # Dashed to distinguish from excitatory
                               zorder=2)  # Above regular synapses
                        drawn_count += 1

            print(f"🔗 Drew {drawn_count} weak lateral inhibitory connections (holes)")

        except Exception as e:
            print(f"⚠️ Error drawing inhibitory holes: {e}")
            import traceback
            traceback.print_exc()

    def set_data_adapter_ref(self, data_adapter):
        """Set reference to data adapter for synapse access"""
        self._data_adapter_ref = data_adapter

    def _create_layout(self):
        """Create the grid layout for main visualization (simplified from NEST)"""
        gs = gridspec.GridSpec(
            2, 3,  # Simplified: 2x3 grid (removed empty bottom row)
            height_ratios=[4, 1],
            width_ratios=[4, 1, 1],
            hspace=0.3, wspace=0.3,
            left=0.05, right=0.95,
            top=0.85, bottom=0.25  # More space at bottom for navigation controls
        )

        # Main raster plot (biggest area)
        self.axes['raster'] = self.fig.add_subplot(gs[0, :])  # Top row, all columns

        # Weight histograms (bottom row)
        self.axes['excitatory_weights'] = self.fig.add_subplot(gs[1, 0])
        self.axes['inhibitory_weights'] = self.fig.add_subplot(gs[1, 1])
        self.axes['stats'] = self.fig.add_subplot(gs[1, 2])

        print("NEST-style layout created (2x3 grid)")

    def _setup_color_mappings(self):
        """Setup color mappings for letters (adapted from phonemes)"""
        # Color mapping for 26 letters
        letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        self.letter_colors = {}
        colors = plt.cm.tab20(np.linspace(0, 1, 26))

        for i, letter in enumerate(letters):
            self.letter_colors[letter] = colors[i]

        print(f"Setup color mappings for {len(letters)} letters")

    def update_display(self, brian2_results):
        """Update all visualization components with Brian2 results"""
        print(f"🔍 Updating NEST-style display with Brian2 data...")

        try:
            # Convert Brian2 data to NEST-style format
            nest_style_data = self.data_adapter.convert_to_nest_format(brian2_results)

            # Update all plots using NEST-style approach
            self._update_raster_plot(nest_style_data)
            self._update_weight_plots(nest_style_data)
            self._update_stats(nest_style_data)

            # Simple draw - no complex event handling (NEST style)
            self.fig.canvas.draw()
            print("✅ Display updated successfully")

        except Exception as e:
            print(f"❌ Display update failed: {e}")
            import traceback
            traceback.print_exc()

    def _update_raster_plot(self, nest_data):
        """Update raster plot using NEST-style approach"""
        ax = self.axes['raster']
        ax.clear()  # Simple clear - NEST style

        spike_times = nest_data['spike_times']
        neuron_ids = nest_data['neuron_ids']

        # Store current spike data for navigation
        self.current_spike_data = {
            'spike_times': spike_times,
            'neuron_ids': neuron_ids
        }

        print(f"🔍 NEST-style raster: {len(spike_times)} spikes")

        if len(spike_times) == 0:
            ax.text(0.5, 0.5, "No spikes detected",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_xlim(0, 300)
            ax.set_ylim(0, 50)  # Smaller default range when no spikes
            return

        # Update total time span for navigation
        if len(spike_times) > 0:
            self.total_time_span = np.max(spike_times)
            # Update navigation slider range
            if 'time_slider' in self.navigation_widgets:
                max_start = max(0, self.total_time_span - self.time_window_size)
                self.navigation_widgets['time_slider'].valmax = max_start
                self.navigation_widgets['time_slider'].ax.set_xlim(0, max_start)

        # Create compact mapping: group active neurons by letter, remove gaps
        letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        colors = plt.cm.tab20(np.linspace(0, 1, 26))
        neurons_per_letter = 30

        # Group active neurons by letter
        active_letters = {}
        for neuron_id in np.unique(neuron_ids):
            if neuron_id < 780:  # Representation neurons only
                letter_index = neuron_id // neurons_per_letter
                if letter_index < 26:
                    letter = letters[letter_index]
                    if letter not in active_letters:
                        active_letters[letter] = []
                    active_letters[letter].append(neuron_id)

        # Create compact y-mapping: assign consecutive y-positions to active neurons
        neuron_to_y = {}
        y_position = 0
        letter_positions = {}  # Track where each letter group starts for labels

        for letter in sorted(active_letters.keys()):
            letter_positions[letter] = y_position + len(active_letters[letter]) / 2
            for neuron_id in sorted(active_letters[letter]):
                neuron_to_y[neuron_id] = y_position
                y_position += 1

        print(f"🔍 COMPACT MAPPING: {len(active_letters)} active letters, {len(neuron_to_y)} neurons mapped to {y_position} positions")

        # Plot spikes using compact y-positions
        plot_count = 0
        for time, neuron_id in zip(spike_times, neuron_ids):
            if neuron_id in neuron_to_y:  # Only plot mapped neurons
                y_pos = neuron_to_y[neuron_id]
                letter_index = neuron_id // neurons_per_letter
                letter = letters[letter_index]
                color = colors[letter_index]

                # Plot letter symbol at compact y-position
                ax.text(time, y_pos, letter,
                       ha='center', va='center',
                       fontsize=8, color=color)
                plot_count += 1
            elif neuron_id >= 780:  # Inhibitory neurons (keep original approach)
                ax.plot(time, neuron_id, 'r.', markersize=4)
                plot_count += 1

        print(f"🔍 Plotted {plot_count} letter symbols")

        # Set axis properties - use navigation controls if available
        if len(spike_times) > 0:
            latest_time = np.max(spike_times)

            # Auto-follow latest spikes if enabled
            if self.auto_follow_latest:
                view_start = max(0, latest_time - self.time_window_size)
                view_end = latest_time + 50  # 50ms padding
                self.current_time_start = view_start
                # Update slider position if it exists
                if hasattr(self, 'navigation_widgets') and 'time_slider' in self.navigation_widgets:
                    self.navigation_widgets['time_slider'].set_val(view_start)
            elif hasattr(self, 'navigation_widgets') and 'time_slider' in self.navigation_widgets:
                # Use manual navigation
                view_start = self.current_time_start
                view_end = self.current_time_start + self.time_window_size
            else:
                # Default to sliding window showing latest data
                view_start = max(0, latest_time - self.time_window_size)
                view_end = latest_time + 50  # 50ms padding
                self.current_time_start = view_start

            ax.set_xlim(view_start, view_end)
            title_suffix = " (Auto-follow)" if self.auto_follow_latest else ""
            ax.set_title(f'Spike Raster (Letter-coded) - Window: {view_start:.0f}-{view_end:.0f}ms{title_suffix}')
            print(f"🔍 Time window: {view_start:.0f}ms - {view_end:.0f}ms")
        else:
            ax.set_xlim(0, 300)
            ax.set_title('Spike Raster (Letter-coded)')

        # Set compact y-axis based on mapped positions
        if len(spike_times) > 0 and len(neuron_to_y) > 0:
            max_y_pos = max(neuron_to_y.values())
            y_padding = max(1, max_y_pos * 0.05)  # 5% padding or minimum 1

            ax.set_ylim(-y_padding, max_y_pos + y_padding)

            # Create custom y-axis labels showing letter groups
            if letter_positions:
                y_ticks = list(letter_positions.values())
                y_labels = list(letter_positions.keys())
                ax.set_yticks(y_ticks)
                ax.set_yticklabels(y_labels)
                ax.set_ylabel('Letters (Compact View)')

            print(f"🔍 COMPACT Y-AXIS: Range 0 - {max_y_pos}, {len(active_letters)} letter groups")
            print(f"    Letter positions: {letter_positions}")
        else:
            ax.set_ylim(0, 1)  # Default small range when no spikes
            ax.set_ylabel('Neuron Index')
            print("🔍 No spikes - using default y-axis range 0-1")

        # Draw synapses between spiking neurons if enabled (AFTER axis limits are set)
        if self.show_synapses and len(spike_times) > 0:
            self._draw_synapses(ax, spike_times, neuron_ids, neuron_to_y)

        # Draw inhibitory holes (weak lateral inhibitory connections) if enabled
        if self.show_inhibitory_holes and len(spike_times) > 0:
            self._draw_inhibitory_holes(ax, spike_times, neuron_ids, neuron_to_y)
        ax.set_xlabel('Time (ms)')
        ax.set_ylabel('Neuron Index (0-779: Letters, 780+: Inhibitory)')

        # Add legend for inhibitory neurons and synapses
        legend_elements = []
        if len(spike_times) > 0:
            legend_elements.append(plt.Line2D([0], [0], marker='.', color='r', linestyle='None',
                                            markersize=4, label='Inhibitory neurons'))
        if self.show_synapses:
            legend_elements.append(plt.Line2D([0], [0], color='gray', alpha=0.3,
                                            label=f'Synapses >{self.synapse_threshold:.1f}pA'))
        if self.show_inhibitory_holes:
            legend_elements.append(plt.Line2D([0], [0], color='red', alpha=0.5, linestyle='--',
                                            label=f'Inhibitory holes >{self.inhibitory_hole_threshold:.3f}'))
        if legend_elements:
            ax.legend(handles=legend_elements, loc='upper right')

    def _update_weight_plots(self, nest_data):
        """Update weight histograms using NEST-style approach"""
        # Excitatory weights
        if 'excitatory_weights' in nest_data:
            ax = self.axes['excitatory_weights']
            ax.clear()  # Simple clear - NEST style

            weights = nest_data['excitatory_weights']
            # Filter out zero weights for log scale
            weights_nonzero = weights[weights > 0]
            if len(weights_nonzero) > 0:
                ax.hist(weights_nonzero, bins=50, alpha=0.7, color='blue')
                ax.axvline(np.mean(weights_nonzero), color='red', linestyle='--',
                          label=f'μ={np.mean(weights_nonzero):.3f}')
                ax.set_xscale('log')
                ax.legend()
            ax.set_xlabel('Weight (log scale)')
            ax.set_ylabel('Count')
            ax.set_title('Excitatory Weights')

        # Inhibitory weights
        if 'inhibitory_weights' in nest_data:
            ax = self.axes['inhibitory_weights']
            ax.clear()  # Simple clear - NEST style

            weights = nest_data['inhibitory_weights']
            # Filter out zero weights for log scale
            weights_nonzero = weights[weights > 0]
            if len(weights_nonzero) > 0:
                ax.hist(weights_nonzero, bins=50, alpha=0.7, color='red')
                ax.axvline(np.mean(weights_nonzero), color='blue', linestyle='--',
                          label=f'μ={np.mean(weights_nonzero):.4f}')
                ax.set_xscale('log')
                ax.legend()
            ax.set_xlabel('Weight (log scale)')
            ax.set_ylabel('Count')
            ax.set_title('Inhibitory Weights')

    def _update_stats(self, nest_data):
        """Update statistics plot"""
        ax = self.axes['stats']
        ax.clear()  # Simple clear - NEST style

        # Simple stats display
        total_spikes = len(nest_data['spike_times'])
        total_exc_spikes = len([s for s in nest_data['neuron_ids'] if s < 780])
        total_inh_spikes = len([s for s in nest_data['neuron_ids'] if s >= 780])

        ax.text(0.1, 0.8, f"Total Spikes: {total_spikes}", transform=ax.transAxes)
        ax.text(0.1, 0.6, f"Excitatory: {total_exc_spikes}", transform=ax.transAxes)
        ax.text(0.1, 0.4, f"Inhibitory: {total_inh_spikes}", transform=ax.transAxes)
        ax.text(0.1, 0.2, f"Word: {nest_data.get('word', 'unknown')}", transform=ax.transAxes)

        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')
        ax.set_title('Statistics')

    def show(self):
        """Show the visualization"""
        plt.show()