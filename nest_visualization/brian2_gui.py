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
        #self.inhibitory_time_window = 50.0  # ms window for temporal analysis
        self.inhibitory_time_window = 300.0  # increase to include follow through activity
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
            # Title will be updated by control panel with trial counter
            self.title_text = self.fig.suptitle('Brian2 Vogels Inhibitory STDP Network - Trials: 0', fontsize=14)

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

        # Always clear previous synapse overlays, then redraw if enabled
        if hasattr(self, 'current_spike_data'):
            # Clear previous synapse overlays (lines, dots, and arrows)
            # Must collect items to remove first, then remove them (to avoid modifying list during iteration)
            lines_to_remove = [line for line in ax.lines if hasattr(line, '_synapse_line')]
            print(f"🧹 Clearing {len(lines_to_remove)} synapse lines")
            for line in lines_to_remove:
                line.remove()

            # Clear arrow annotations - these are stored separately
            if hasattr(self, '_synapse_annotations'):
                print(f"🧹 Clearing {len(self._synapse_annotations)} stored synapse annotations")
                for annotation in self._synapse_annotations:
                    annotation.remove()
                self._synapse_annotations = []
            else:
                self._synapse_annotations = []

            # Clear any existing legend before rebuilding
            if ax.get_legend() is not None:
                ax.get_legend().remove()

            print(f"🔧 Show synapses: {self.show_synapses}, Show inhibitory holes: {self.show_inhibitory_holes}")

            # Redraw synapses in new time window only if enabled
            if (self.show_synapses or self.show_inhibitory_holes) and hasattr(self, '_last_neuron_to_y'):
                neuron_to_y = self._last_neuron_to_y

                # Redraw synapses in new time window
                if self.show_synapses:
                    print(f"🔧 Drawing excitatory synapses...")
                    self._draw_synapses(ax, spike_times, neuron_ids, neuron_to_y)

                # Redraw inhibitory holes in new time window
                if self.show_inhibitory_holes:
                    print(f"🔧 Drawing inhibitory holes...")
                    self._draw_inhibitory_holes(ax, spike_times, neuron_ids, neuron_to_y)

            # Update legend to reflect current threshold values
            if self.show_synapses or self.show_inhibitory_holes:
                # Get network size for legend
                num_repr = self._data_adapter_ref.network.config.get('num_representation_neurons', 780) if hasattr(self, '_data_adapter_ref') and self._data_adapter_ref.network else 780

                # Rebuild legend with current threshold values
                legend_elements = []
                # Check if there are any spikes (to show inhibitory neuron legend)
                if len(spike_times) > 0 and len(neuron_ids[neuron_ids >= num_repr]) > 0:
                    legend_elements.append(plt.Line2D([0], [0], marker='.', color='r', linestyle='None',
                                                    markersize=4, label='Inhibitory neurons'))
                if self.show_synapses:
                    legend_elements.append(plt.Line2D([0], [0], color='red', alpha=0.5,
                                                    label=f'Synapses >{self.synapse_threshold:.1f}pA'))
                if self.show_inhibitory_holes:
                    legend_elements.append(plt.Line2D([0], [0], color='orange', alpha=0.5, linestyle='--',
                                                    label=f'Inhibitory holes <{self.inhibitory_hole_threshold:.4f}'))
                if legend_elements:
                    ax.legend(handles=legend_elements, loc='upper right')

            # Debug: Show final counts
            annotation_count = len(self._synapse_annotations) if hasattr(self, '_synapse_annotations') else 0
            print(f"🔧 After clearing/redrawing: {len([l for l in ax.lines if hasattr(l, '_synapse_line')])} lines, {annotation_count} annotations")

        # Force immediate update of the figure
        self.fig.canvas.draw()
        self.fig.canvas.flush_events()

        print(f"🔍 Time window updated: {view_start:.0f}ms - {view_end:.0f}ms")

    def _draw_synapses(self, ax, spike_times, neuron_ids, neuron_to_y):
        """Draw synapses between spiking neurons above threshold using compact mapping"""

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

                # Count spikes by neuron type (use dynamic network size)
                num_repr = network.config.get('num_representation_neurons', 780)
                repr_spiking = [n for n in spiking_list if n < num_repr]
                inhib_spiking = [n for n in spiking_list if n >= num_repr]
                print(f"🔍 Representation neurons spiking: {len(repr_spiking)} (neurons 0-{num_repr-1})")
                print(f"🔍 Inhibitory neurons spiking: {len(inhib_spiking)} (neurons {num_repr}+)")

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
            synapse_mask = (
                np.isin(pre_neurons, list(spiking_neurons)) &
                np.isin(post_neurons, list(spiking_neurons)) &
                (weights >= self.synapse_threshold)
            )

            valid_synapses = np.sum(synapse_mask)
            print(f"🔍 Valid synapses to draw: {valid_synapses}")

            if valid_synapses > 0:
                # Get connections to draw
                draw_pre = pre_neurons[synapse_mask]
                draw_post = post_neurons[synapse_mask]
                draw_weights = weights[synapse_mask]

                # Create mapping of connections for efficient lookup
                excitatory_connections = {}
                for pre, post, weight in zip(draw_pre, draw_post, draw_weights):
                    if pre != post:  # Avoid self-connections
                        if pre not in excitatory_connections:
                            excitatory_connections[pre] = []
                        excitatory_connections[pre].append((post, weight))

                print(f"🔍 Excitatory connections between spiking neurons: {sum(len(v) for v in excitatory_connections.values())}")

                # Draw causal excitatory connections with arrows
                drawn_count = 0
                for pre_neuron, connections in excitatory_connections.items():
                    if pre_neuron not in neuron_to_y:
                        continue

                    # Find spike times for pre neuron in current window
                    pre_spikes_mask = (neuron_ids == pre_neuron) & window_mask
                    pre_spike_times = spike_times[pre_spikes_mask]

                    if len(pre_spike_times) == 0:
                        continue

                    pre_y = neuron_to_y[pre_neuron]

                    # Limit connections per neuron to avoid clutter (like inhibitory holes)
                    for post_neuron, weight in connections[:9]:  # Max 9 connections per neuron
                        if post_neuron not in neuron_to_y:
                            continue

                        # Find spike times for post neuron in current window
                        post_spikes_mask = (neuron_ids == post_neuron) & window_mask
                        post_spike_times = spike_times[post_spikes_mask]

                        if len(post_spike_times) == 0:
                            continue

                        # Find causally-related spike pairs (post fires shortly after pre)
                        causal_pairs = []
                        for pre_time in pre_spike_times:
                            for post_time in post_spike_times:
                                time_diff = post_time - pre_time
                                # Only show if post fires 0.5-20ms after pre (causal window for excitation)
                                if 0.5 <= time_diff <= 20.0:
                                    causal_pairs.append((pre_time, post_time, time_diff))

                        # Draw arrow for each causally-related spike pair
                        for pre_time, post_time, time_diff in causal_pairs:
                            post_y = neuron_to_y[post_neuron]

                            # Calculate arrow properties based on weight
                            alpha = min(0.8, max(0.3, weight / 10.0))
                            linewidth = min(2.5, max(0.8, weight / 5.0))
                            color = 'red'

                            # Draw arrow from pre to post showing causal direction
                            arrow = ax.annotate('', xy=(post_time, post_y), xytext=(pre_time, pre_y),
                                       arrowprops=dict(arrowstyle='->', color=color, alpha=alpha,
                                                     lw=linewidth, shrinkA=0, shrinkB=0),
                                       zorder=1)  # Below inhibitory synapses

                            # Store annotation for later clearing
                            if not hasattr(self, '_synapse_annotations'):
                                self._synapse_annotations = []
                            self._synapse_annotations.append(arrow)
                            drawn_count += 1

                print(f"🔗 Drew {drawn_count} excitatory synapses above {self.synapse_threshold:.1f}pA threshold (causal pairs)")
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

            # Find lateral connections above threshold (original implementation: stronger weights shown)
            # In lateral inhibition context: higher (less negative) weights = relatively weaker inhibition
			# Swapped sign around again, < means "weak_mask", displays synapses weaker than threshold
            strong_mask = weights < self.inhibitory_hole_threshold
            strong_pre = pre_neurons[strong_mask]
            strong_post = post_neurons[strong_mask]
            strong_weights = weights[strong_mask]

            print(f"🔍 Found {len(strong_pre)} lateral connections above {self.inhibitory_hole_threshold:.3f}")

            # DEBUG: Show weight statistics
            print(f"🔍 All lateral weights: min={weights.min():.4f}, max={weights.max():.4f}, mean={weights.mean():.4f}")
            if len(strong_weights) > 0:
                print(f"🔍 Above threshold weights: min={strong_weights.min():.4f}, max={strong_weights.max():.4f}, mean={strong_weights.mean():.4f}")
            else:
                print(f"🔍 Above threshold weights: (none found)")

            # DEBUG: Show first few connections above threshold
            if len(strong_pre) > 0:
                sample_size = min(5, len(strong_pre))
                print(f"🔍 First {sample_size} connections above threshold:")
                for i in range(sample_size):
                    print(f"  {strong_pre[i]} → {strong_post[i]}: {strong_weights[i]:.4f}")

            if len(strong_pre) == 0:
                print("🔍 No lateral connections above threshold to display")
                return

            # Get current time window
            current_view_start = ax.get_xlim()[0]
            current_view_end = ax.get_xlim()[1]

            # Find neurons that spiked in current window
            window_mask = (spike_times >= current_view_start) & (spike_times <= current_view_end)
            spiking_neurons = set(neuron_ids[window_mask])

            # Only consider representation neurons for lateral connections (use dynamic network size)
            num_repr = network.config.get('num_representation_neurons', 780)
            repr_spiking = {n for n in spiking_neurons if n < num_repr}

            print(f"🔍 Representation neurons spiking in window: {len(repr_spiking)}")

            if len(repr_spiking) == 0:
                print("🔍 No representation neurons spiking in window")
                return

            # Create mapping of lateral connections between currently spiking neurons (restore original functionality)
            lateral_connections = {}
            filtered_count = 0
            for pre, post, weight in zip(strong_pre, strong_post, strong_weights):
                if pre in repr_spiking and post in repr_spiking and pre != post:
                    if pre not in lateral_connections:
                        lateral_connections[pre] = []
                    lateral_connections[pre].append((post, weight))
                else:
                    filtered_count += 1

            print(f"🔍 Lateral connections between spiking neurons: {sum(len(v) for v in lateral_connections.values())}")
            print(f"🔍 Filtered out {filtered_count} connections (neurons not spiking or self-connections)")

            # Draw lateral connections between spiking neurons (original implementation)
            drawn_count = 0
            for pre_neuron, connections in lateral_connections.items():
                if pre_neuron not in neuron_to_y:
                    continue

                # Find spike times for pre neuron in current window
                pre_spikes_mask = (neuron_ids == pre_neuron) & window_mask
                pre_spike_times = spike_times[pre_spikes_mask]

                if len(pre_spike_times) == 0:
                    continue

                pre_time = pre_spike_times[0]  # Use first spike
                pre_y = neuron_to_y[pre_neuron]

                # Limit connections per neuron to avoid clutter
                #for post_neuron, weight in connections[:3]:  # Max 3 connections per neuron
                for post_neuron, weight in connections[:9]:  # RJ More connections so more complete view
                    if post_neuron not in neuron_to_y:
                        continue

                    # Find spike times for post neuron in current window
                    post_spikes_mask = (neuron_ids == post_neuron) & window_mask
                    post_spike_times = spike_times[post_spikes_mask]

                    if len(post_spike_times) == 0:
                        continue

                    # Find causally-related spike pairs for lateral inhibition
                    causal_pairs = []
                    for pre_time in pre_spike_times:
                        for post_time in post_spike_times:
                            time_diff = post_time - pre_time
                            # Only show if post fires 0.5-20ms after pre (causal window for inhibition)
                            if 0.5 <= time_diff <= 20.0:
                                causal_pairs.append((pre_time, post_time, time_diff))

                    # Draw connections for each causally-related spike pair
                    for pre_time, post_time, time_diff in causal_pairs:
                        post_y = neuron_to_y[post_neuron]
                        pre_y = neuron_to_y[pre_neuron]

                        # Draw lateral inhibitory connection with arrow showing direction
                        alpha = max(0.4, 0.7 - min(abs(weight) / 50.0, 0.6))  # Original alpha calculation
                        linewidth = max(1.2, 1.0 + (abs(weight) / 50.0))  # Original linewidth calculation
                        color = 'orange' if weight > -20 else 'darkorange'  # Original color scheme

                        # Draw arrow from pre to post showing causal direction (dashed for inhibitory)
                        arrow = ax.annotate('', xy=(post_time, post_y), xytext=(pre_time, pre_y),
                                   arrowprops=dict(arrowstyle='->', color=color, alpha=alpha,
                                                 lw=linewidth, linestyle='--', shrinkA=0, shrinkB=0),
                                   zorder=2)  # Above regular synapses

                        # Store annotation for later clearing
                        if not hasattr(self, '_synapse_annotations'):
                            self._synapse_annotations = []
                        self._synapse_annotations.append(arrow)
                        drawn_count += 1

            print(f"🔗 Drew {drawn_count} lateral inhibitory connections between spiking neurons")

        except Exception as e:
            print(f"⚠️ Error drawing inhibitory holes: {e}")
            import traceback
            traceback.print_exc()

    def set_data_adapter_ref(self, data_adapter):
        """Set reference to data adapter for synapse access"""
        self._data_adapter_ref = data_adapter

    def set_control_panel_ref(self, control_panel):
        """Set reference to control panel for trial counter access"""
        self._control_panel_ref = control_panel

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
        # Get neurons_per_letter from network configuration
        neurons_per_letter = self._data_adapter_ref.network.config.get('neurons_per_letter', 30) if hasattr(self, '_data_adapter_ref') and self._data_adapter_ref.network else 30

        # Group active neurons by letter (use dynamic network size)
        num_repr = self._data_adapter_ref.network.config.get('num_representation_neurons', 780) if hasattr(self, '_data_adapter_ref') and self._data_adapter_ref.network else 780
        active_letters = {}
        for neuron_id in np.unique(neuron_ids):
            if neuron_id < num_repr:  # Representation neurons only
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

        # Add inhibitory neurons to mapping (compact positions after letters)
        inhibitory_neurons = set(neuron_ids[neuron_ids >= num_repr])
        if len(inhibitory_neurons) > 0:
            # Add gap and label for inhibitory section
            y_position += 2  # Small gap
            inhib_start_y = y_position
            for inhib_id in sorted(inhibitory_neurons):
                neuron_to_y[inhib_id] = y_position
                y_position += 1
            letter_positions['Inhib'] = (inhib_start_y + y_position - 1) / 2

        print(f"🔍 COMPACT MAPPING: {len(active_letters)} active letters, {len(inhibitory_neurons)} inhibitory, {len(neuron_to_y)} total neurons mapped to {y_position} positions")

        # Plot spikes using compact y-positions
        plot_count = 0
        for time, neuron_id in zip(spike_times, neuron_ids):
            if neuron_id in neuron_to_y:  # All mapped neurons
                y_pos = neuron_to_y[neuron_id]
                if neuron_id < num_repr:  # Representation neurons - show as letters
                    letter_index = neuron_id // neurons_per_letter
                    letter = letters[letter_index]
                    color = colors[letter_index]
                    # Plot letter symbol at compact y-position
                    ax.text(time, y_pos, letter,
                           ha='center', va='center',
                           fontsize=8, color=color)
                else:  # Inhibitory neurons - show as red dots
                    ax.plot(time, y_pos, 'r.', markersize=4)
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

        # Set compact y-axis based on mapped positions (all neurons now use compact mapping)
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

        # Store neuron mapping for time axis updates
        self._last_neuron_to_y = neuron_to_y

        # Draw synapses between spiking neurons if enabled (AFTER axis limits are set)
        if self.show_synapses and len(spike_times) > 0:
            self._draw_synapses(ax, spike_times, neuron_ids, neuron_to_y)

        # Draw inhibitory holes (weak lateral inhibitory connections) if enabled
        if self.show_inhibitory_holes and len(spike_times) > 0:
            self._draw_inhibitory_holes(ax, spike_times, neuron_ids, neuron_to_y)
        ax.set_xlabel('Time (ms)')
        # Use dynamic network size for axis label
        ax.set_ylabel(f'Neuron Index (0-{num_repr-1}: Letters, {num_repr}+: Inhibitory)')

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
                                            label=f'Inhibitory holes <{self.inhibitory_hole_threshold:.4f}'))
        if legend_elements:
            ax.legend(handles=legend_elements, loc='upper right')

    def _update_weight_plots(self, nest_data):
        """Update weight histograms using NEST-style approach"""
        # Excitatory weights
        if 'excitatory_weights' in nest_data:
            ax = self.axes['excitatory_weights']
            ax.clear()  # Simple clear - NEST style

            weights = nest_data['excitatory_weights']
            if len(weights) > 0:
                n, bins, patches = ax.hist(weights, bins=100, alpha=0.7, color='lightgreen', edgecolor='black')
                ax.set_yscale('log')

                mean_weight = np.mean(weights)
                std_weight = np.std(weights)
                min_weight = np.min(weights)
                max_weight = np.max(weights)

                ax.axvline(mean_weight, color='red', linestyle='--',
                          label=f'μ={mean_weight:.3f}')
                ax.legend()
                ax.set_xlim(min_weight - 0.01, max_weight + 0.01)
            ax.set_xlabel('Excitatory Synapse Weights (pA)')
            ax.set_ylabel('Frequency (Log)')
            ax.set_title(f'Excitatory Weights (μ={mean_weight:.1f}, σ={std_weight:.1f})')

        # Inhibitory weights
        if 'inhibitory_weights' in nest_data:
            ax = self.axes['inhibitory_weights']
            ax.clear()  # Simple clear - NEST style

            weights = nest_data['inhibitory_weights']
            if len(weights) > 0:
                n, bins, patches = ax.hist(weights, bins=100, alpha=0.7, color='skyblue', edgecolor='black')
                ax.set_yscale('log')

                mean_weight = np.mean(weights)
                std_weight = np.std(weights)
                min_weight = np.min(weights)
                max_weight = np.max(weights)

                ax.axvline(mean_weight, color='blue', linestyle='--',
                          label=f'μ={mean_weight:.4f}')
                ax.legend()
                ax.set_xlim(min_weight - 0.001, max_weight + 0.001)
            ax.set_xlabel('Lateral Inhibitory Synapse Weights')
            ax.set_ylabel('Frequency (Log)')
            ax.set_title(f'Inhibitory Weights (μ={mean_weight:.4f}, σ={std_weight:.4f})')

    def _update_stats(self, nest_data):
        """Update statistics plot"""
        ax = self.axes['stats']
        ax.clear()  # Simple clear - NEST style

        # Simple stats display (use dynamic network size)
        num_repr = self._data_adapter_ref.network.config.get('num_representation_neurons', 780) if hasattr(self, '_data_adapter_ref') and self._data_adapter_ref.network else 780
        total_spikes = len(nest_data['spike_times'])
        total_exc_spikes = len([s for s in nest_data['neuron_ids'] if s < num_repr])
        total_inh_spikes = len([s for s in nest_data['neuron_ids'] if s >= num_repr])

        ax.text(0.1, 0.8, f"Total Spikes: {total_spikes}", transform=ax.transAxes)
        ax.text(0.1, 0.6, f"Excitatory: {total_exc_spikes}", transform=ax.transAxes)
        ax.text(0.1, 0.4, f"Inhibitory: {total_inh_spikes}", transform=ax.transAxes)
        ax.text(0.1, 0.2, f"Word: {nest_data.get('word', 'unknown')}", transform=ax.transAxes)

        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')
        ax.set_title('Statistics')

    def show_letter_pair_analysis(self):
        """Create a separate window showing letter pair weight analysis"""
        try:
            print("📊 Creating Letter Pair Weight Analysis window...")

            # Create new figure for letter pair analysis
            fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))

            # Get trial count from control panel if available
            trial_count = 0
            if hasattr(self, '_control_panel_ref') and hasattr(self._control_panel_ref, 'total_trials_completed'):
                trial_count = self._control_panel_ref.total_trials_completed

            fig.suptitle(f'Letter Pair Weight Analysis - Brian2 - Trials: {trial_count}', fontsize=16, fontweight='bold')

            # Get network reference
            if not hasattr(self, '_data_adapter_ref') or not self._data_adapter_ref.network:
                ax1.text(0.5, 0.5, "No network data available", ha='center', va='center', transform=ax1.transAxes)
                plt.tight_layout()
                plt.show(block=False)
                return

            network = self._data_adapter_ref.network

            # Analyze excitatory weights
            self._analyze_excitatory_weights(ax1, network)

            # Analyze largest 15 and smallest 15 lateral inhibitory weights
            self._analyze_extreme_lateral_weights(ax2, network)

            # Create heat maps for all letter relations
            self._create_weight_matrices(ax3, ax4, network)

            plt.tight_layout()
            plt.show(block=False)

            print("✅ Letter pair weight analysis displayed in separate window")

        except Exception as e:
            print(f"❌ Error creating letter pair analysis: {e}")
            import traceback
            traceback.print_exc()

    def _analyze_excitatory_weights(self, ax, network):
        """Analyze excitatory (forward) weight distributions by letter pairs"""
        try:
            if not hasattr(network, 'main_forward_synapses'):
                ax.text(0.5, 0.5, "No forward synapses available", ha='center', va='center', transform=ax.transAxes)
                return

            # Get synaptic connections and weights
            synapses = network.main_forward_synapses
            pre_neurons = synapses.i[:]
            post_neurons = synapses.j[:]
            weights = synapses.w[:] * 1000.0  # Convert to pA

            print(f"📊 Analyzing {len(weights)} excitatory synapses")
            print(f"📊 Weight range: {np.min(weights):.3f} - {np.max(weights):.3f} pA")

            # Group weights by letter pairs
            letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
            neurons_per_letter = network.config.get('neurons_per_letter', 30)
            num_repr = network.config.get('num_representation_neurons', 780)
            pair_weights = {}

            for pre, post, weight in zip(pre_neurons, post_neurons, weights):
                if pre < num_repr and post < num_repr:  # Only representation neurons
                    pre_letter = letters[pre // neurons_per_letter] if pre // neurons_per_letter < 26 else '?'
                    post_letter = letters[post // neurons_per_letter] if post // neurons_per_letter < 26 else '?'

                    if pre_letter != '?' and post_letter != '?':
                        pair_key = f"{pre_letter}→{post_letter}"
                        if pair_key not in pair_weights:
                            pair_weights[pair_key] = []
                        pair_weights[pair_key].append(weight)

            # Debug: Show all pairs before filtering
            print(f"📊 Total letter pairs found: {len(pair_weights)}")
            if len(pair_weights) > 0:
                sample_pairs = list(pair_weights.items())[:5]
                for pair, weights in sample_pairs:
                    avg_w = np.mean(weights) if weights else 0
                    print(f"    {pair}: {len(weights)} connections, avg weight: {avg_w:.6f}")

            # Convert to list and sort by average weight (highest first)
            all_pairs = []
            for pair, weights_list in pair_weights.items():
                if len(weights_list) >= 1:  # At least 1 connection
                    avg_weight = np.mean(weights_list)
                    all_pairs.append((pair, weights_list, avg_weight))

            # Sort by weight strength and take top connections
            all_pairs.sort(key=lambda x: x[2], reverse=True)
            top_pairs = all_pairs[:20]  # Show top 20 highest weight pairs

            print(f"📊 Showing top 20 letter pairs by weight (out of {len(all_pairs)} total)")
            for i, (pair, weights, avg_w) in enumerate(top_pairs[:5]):
                print(f"    #{i+1}: {pair} = {avg_w:.3f} pA ({len(weights)} connections)")

            if len(top_pairs) == 0:
                ax.text(0.5, 0.5, "No letter pairs found", ha='center', va='center', transform=ax.transAxes)
                ax.set_title("Excitatory Weight Distribution")
                return

            # Create bar plot
            pair_names = [pair[0] for pair in top_pairs]
            avg_weights = [pair[2] for pair in top_pairs]
            std_weights = [np.std(pair[1]) for pair in top_pairs]

            x_pos = np.arange(len(pair_names))
            bars = ax.bar(x_pos, avg_weights, yerr=std_weights, capsize=3, alpha=0.7, color='blue')

            ax.set_title(f"Excitatory Weights: Top {len(top_pairs)} Letter Pairs")
            ax.set_xlabel("Letter Pairs")
            ax.set_ylabel("Average Weight (pA)")
            ax.set_xticks(x_pos)
            ax.set_xticklabels(pair_names, rotation=45, ha='right')

            # Add value labels on bars
            for i, (bar, weight) in enumerate(zip(bars, avg_weights)):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + std_weights[i],
                       f'{weight:.2f}', ha='center', va='bottom', fontsize=8)

            ax.grid(True, alpha=0.3)

        except Exception as e:
            print(f"❌ Error analyzing excitatory weights: {e}")
            ax.text(0.5, 0.5, f"Error: {str(e)}", ha='center', va='center', transform=ax.transAxes)

    def _analyze_extreme_lateral_weights(self, ax, network):
        """Analyze largest 15 and smallest 15 lateral inhibitory weights by letter pairs"""
        try:
            if not hasattr(network, 'lateral_inhibitory_synapses'):
                ax.text(0.5, 0.5, "No lateral inhibitory synapses available", ha='center', va='center', transform=ax.transAxes)
                return

            # Get lateral inhibitory connections and weights
            synapses = network.lateral_inhibitory_synapses
            pre_neurons = synapses.i[:]
            post_neurons = synapses.j[:]
            weights = synapses.w[:]

            print(f"📊 Analyzing {len(weights)} lateral inhibitory synapses")
            print(f"📊 Lateral weight range: {np.min(weights):.6f} - {np.max(weights):.6f}")

            # Group weights by letter pairs
            letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
            neurons_per_letter = network.config.get('neurons_per_letter', 30)
            num_repr = network.config.get('num_representation_neurons', 780)
            pair_weights = {}

            for pre, post, weight in zip(pre_neurons, post_neurons, weights):
                if pre < num_repr and post < num_repr:  # Only representation neurons
                    pre_letter = letters[pre // neurons_per_letter] if pre // neurons_per_letter < 26 else '?'
                    post_letter = letters[post // neurons_per_letter] if post // neurons_per_letter < 26 else '?'

                    if pre_letter != '?' and post_letter != '?':  # Allow same-letter connections
                        pair_key = f"{pre_letter}→{post_letter}"
                        if pair_key not in pair_weights:
                            pair_weights[pair_key] = []
                        pair_weights[pair_key].append(weight)

            # Filter pairs with sufficient connections
            filtered_pairs = []
            for pair, weights_list in pair_weights.items():
                if len(weights_list) >= 3:  # At least 3 connections (less strict than excitatory)
                    avg_weight = np.mean(weights_list)
                    std_weight = np.std(weights_list)
                    filtered_pairs.append((pair, weights_list, avg_weight, std_weight))

            print(f"📊 Found {len(filtered_pairs)} lateral inhibitory letter pairs")

            if len(filtered_pairs) == 0:
                ax.text(0.5, 0.5, "No lateral inhibitory pairs found", ha='center', va='center', transform=ax.transAxes)
                ax.set_title("Lateral Inhibitory Weight Analysis")
                return

            # Sort by weight strength and get extremes
            filtered_pairs.sort(key=lambda x: x[2], reverse=True)  # Sort by average weight
            n_total = len(filtered_pairs)

            # Select highest and lowest weights
            if n_total >= 30:
                highest_15 = filtered_pairs[:15]  # 15 highest weights
                lowest_15 = filtered_pairs[-15:]  # 15 lowest weights
                selected_pairs = highest_15 + lowest_15
                colors = ['blue'] * 15 + ['red'] * 15  # Blue for highest, red for lowest
                title_suffix = "15 Highest + 15 Lowest"
            else:
                # If fewer pairs available, split them in half
                mid_point = n_total // 2
                highest_pairs = filtered_pairs[:mid_point]
                lowest_pairs = filtered_pairs[mid_point:]
                selected_pairs = highest_pairs + lowest_pairs
                colors = ['blue'] * len(highest_pairs) + ['red'] * len(lowest_pairs)
                title_suffix = f"{len(highest_pairs)} Highest + {len(lowest_pairs)} Lowest"

            # Create bar plot
            pair_names = [pair[0] for pair in selected_pairs]
            avg_weights = [pair[2] for pair in selected_pairs]
            std_weights = [pair[3] for pair in selected_pairs]

            x_pos = np.arange(len(pair_names))
            bars = ax.bar(x_pos, avg_weights, yerr=std_weights, capsize=2, alpha=0.7, color=colors)

            ax.set_title(f"Lateral Inhibitory Weights: {title_suffix}")
            ax.set_xlabel("Letter Pairs")
            ax.set_ylabel("Average Weight")
            ax.set_xticks(x_pos)
            ax.set_xticklabels(pair_names, rotation=45, ha='right', fontsize=8)

            # Add value labels on bars
            for i, (bar, weight) in enumerate(zip(bars, avg_weights)):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + std_weights[i],
                       f'{weight:.4f}', ha='center', va='bottom', fontsize=6)

            # Add legend
            from matplotlib.patches import Patch
            legend_elements = [
                Patch(facecolor='blue', alpha=0.7, label='Highest Weights'),
                Patch(facecolor='red', alpha=0.7, label='Lowest Weights')
            ]
            ax.legend(handles=legend_elements, loc='upper right')

            ax.grid(True, alpha=0.3)

        except Exception as e:
            print(f"❌ Error analyzing lateral inhibitory weights: {e}")
            ax.text(0.5, 0.5, f"Error: {str(e)}", ha='center', va='center', transform=ax.transAxes)

    def _create_weight_matrices(self, ax3, ax4, network):
        """Create heat maps for all letter relations in both excitatory and lateral inhibitory connections"""
        try:
            letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
            neurons_per_letter = network.config.get('neurons_per_letter', 30)
            n_letters = 26

            # Initialize weight matrices for letter-to-letter averages
            excitatory_matrix = np.zeros((n_letters, n_letters))
            inhibitory_matrix = np.zeros((n_letters, n_letters))
            exc_count_matrix = np.zeros((n_letters, n_letters))
            inh_count_matrix = np.zeros((n_letters, n_letters))

            # Process excitatory weights
            if hasattr(network, 'main_forward_synapses'):
                synapses = network.main_forward_synapses
                pre_neurons = synapses.i[:]
                post_neurons = synapses.j[:]
                weights = synapses.w[:] * 1000.0  # Convert to pA

                # Get network size for filtering
                num_repr = network.config.get('num_representation_neurons', 780)

                for pre, post, weight in zip(pre_neurons, post_neurons, weights):
                    if pre < num_repr and post < num_repr:  # Only representation neurons
                        pre_letter_idx = pre // neurons_per_letter
                        post_letter_idx = post // neurons_per_letter
                        if pre_letter_idx < 26 and post_letter_idx < 26:
                            excitatory_matrix[pre_letter_idx, post_letter_idx] += weight
                            exc_count_matrix[pre_letter_idx, post_letter_idx] += 1

                # Average the weights
                with np.errstate(divide='ignore', invalid='ignore'):
                    excitatory_matrix = np.divide(excitatory_matrix, exc_count_matrix,
                                                out=np.zeros_like(excitatory_matrix),
                                                where=exc_count_matrix!=0)

                print(f"📊 Excitatory matrix: {np.count_nonzero(excitatory_matrix)} non-zero letter pairs")
                print(f"📊 Excitatory range: {np.min(excitatory_matrix):.3f} - {np.max(excitatory_matrix):.3f} pA")

            # Process lateral inhibitory weights
            if hasattr(network, 'lateral_inhibitory_synapses'):
                synapses = network.lateral_inhibitory_synapses
                pre_neurons = synapses.i[:]
                post_neurons = synapses.j[:]
                weights = synapses.w[:]

                # Get network size for filtering
                num_repr = network.config.get('num_representation_neurons', 780)

                for pre, post, weight in zip(pre_neurons, post_neurons, weights):
                    if pre < num_repr and post < num_repr:  # Only representation neurons
                        pre_letter_idx = pre // neurons_per_letter
                        post_letter_idx = post // neurons_per_letter
                        if pre_letter_idx < 26 and post_letter_idx < 26:
                            inhibitory_matrix[pre_letter_idx, post_letter_idx] += weight
                            inh_count_matrix[pre_letter_idx, post_letter_idx] += 1

                # Average the weights
                with np.errstate(divide='ignore', invalid='ignore'):
                    inhibitory_matrix = np.divide(inhibitory_matrix, inh_count_matrix,
                                                out=np.zeros_like(inhibitory_matrix),
                                                where=inh_count_matrix!=0)

                print(f"📊 Inhibitory matrix: {np.count_nonzero(inhibitory_matrix)} non-zero letter pairs")
                print(f"📊 Inhibitory range: {np.min(inhibitory_matrix):.6f} - {np.max(inhibitory_matrix):.6f}")

            # Create excitatory heat map (ax3)
            if np.any(excitatory_matrix > 0):
                im1 = ax3.imshow(excitatory_matrix, cmap='viridis', aspect='auto')
                ax3.set_title("Excitatory Weights: Letter→Letter")
                ax3.set_xlabel("To Letter")
                ax3.set_ylabel("From Letter")

                # Set tick labels
                ax3.set_xticks(range(n_letters))
                ax3.set_yticks(range(n_letters))
                ax3.set_xticklabels(list(letters))
                ax3.set_yticklabels(list(letters))

                # Add colorbar
                plt.colorbar(im1, ax=ax3, label='Weight (pA)')
            else:
                ax3.text(0.5, 0.5, "No excitatory letter relations", ha='center', va='center', transform=ax3.transAxes)
                ax3.set_title("Excitatory Weights: Letter→Letter")

            # Create lateral inhibitory heat map (ax4)
            if np.any(inhibitory_matrix > 0):
                im2 = ax4.imshow(inhibitory_matrix, cmap='Reds', aspect='auto')
                ax4.set_title("Lateral Inhibitory Weights: Letter→Letter")
                ax4.set_xlabel("To Letter")
                ax4.set_ylabel("From Letter")

                # Set tick labels
                ax4.set_xticks(range(n_letters))
                ax4.set_yticks(range(n_letters))
                ax4.set_xticklabels(list(letters))
                ax4.set_yticklabels(list(letters))

                # Add colorbar
                plt.colorbar(im2, ax=ax4, label='Weight')
            else:
                ax4.text(0.5, 0.5, "No lateral inhibitory letter relations", ha='center', va='center', transform=ax4.transAxes)
                ax4.set_title("Lateral Inhibitory Weights: Letter→Letter")

            print("✅ Weight matrices heat maps created")

        except Exception as e:
            print(f"❌ Error creating weight matrices: {e}")
            ax3.text(0.5, 0.5, f"Error: {str(e)}", ha='center', va='center', transform=ax3.transAxes)
            ax4.text(0.5, 0.5, f"Error: {str(e)}", ha='center', va='center', transform=ax4.transAxes)
            import traceback
            traceback.print_exc()

    def show(self):
        """Show the visualization"""
        plt.show()
