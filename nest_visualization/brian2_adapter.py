"""
Brian2 Data Adapter for NEST-style Visualization
Converts Brian2 simulation results to NEST-compatible format
"""

import numpy as np


class Brian2DataAdapter:
    """Adapts Brian2 simulation results to NEST-style format"""

    def __init__(self, network):
        self.network = network

    def convert_to_nest_format(self, brian2_results):
        """Convert Brian2 results to NEST-style data format"""

        print("🔄 Converting Brian2 data to NEST format...")

        # Extract spike data from Brian2 results
        repr_spikes = brian2_results['repr_spikes']
        inhib_spikes = brian2_results['inhib_spikes']

        # Convert Brian2 spike data to simple arrays
        # Brian2 times are in seconds, convert to milliseconds
        repr_times_ms = repr_spikes.t * 1000.0
        repr_neuron_ids = repr_spikes.i

        inhib_times_ms = inhib_spikes.t * 1000.0
        # Offset inhibitory neurons to appear after representation neurons
        num_repr = self.network.config.get('num_representation_neurons', 780)
        inhib_neuron_ids = inhib_spikes.i + num_repr

        # Combine representation and inhibitory spikes
        all_spike_times = np.concatenate([repr_times_ms, inhib_times_ms])
        all_neuron_ids = np.concatenate([repr_neuron_ids, inhib_neuron_ids])

        # Sort by time
        sort_indices = np.argsort(all_spike_times)
        sorted_times = all_spike_times[sort_indices]
        sorted_ids = all_neuron_ids[sort_indices]

        print(f"🔄 Converted {len(sorted_times)} total spikes:")
        print(f"   - {len(repr_times_ms)} representation spikes")
        print(f"   - {len(inhib_times_ms)} inhibitory spikes")

        # Extract weight data if available
        excitatory_weights = []
        inhibitory_weights = []

        if self.network and hasattr(self.network, 'main_forward_synapses'):
            try:
                excitatory_weights = np.array(self.network.main_forward_synapses.w[:])
                print(f"🔄 Extracted {len(excitatory_weights)} excitatory weights")
            except Exception as e:
                print(f"⚠️  Could not extract excitatory weights: {e}")

        if self.network and hasattr(self.network, 'lateral_inhibitory_synapses'):
            try:
                inhibitory_weights = np.array(self.network.lateral_inhibitory_synapses.w[:])
                print(f"🔄 Extracted {len(inhibitory_weights)} inhibitory weights")
            except Exception as e:
                print(f"⚠️  Could not extract inhibitory weights: {e}")

        # Create NEST-style data structure
        nest_data = {
            'spike_times': sorted_times,
            'neuron_ids': sorted_ids,
            'excitatory_weights': excitatory_weights,
            'inhibitory_weights': inhibitory_weights,
            'word': getattr(self.network, 'current_word', 'unknown'),
            'trial_info': {
                'total_spikes': len(sorted_times),
                'repr_spikes': len(repr_times_ms),
                'inhib_spikes': len(inhib_times_ms),
                'duration_ms': 300.0  # Fixed duration
            }
        }

        print("✅ Brian2 to NEST conversion complete")
        return nest_data

    def get_network_stats(self):
        """Get network statistics in NEST-compatible format"""
        if not self.network:
            return {}

        num_repr = self.network.config.get('num_representation_neurons', 780)
        num_inhib = self.network.config.get('num_inhibitory_neurons', 50)

        stats = {
            'total_neurons': num_repr + num_inhib,
            'representation_neurons': num_repr,
            'inhibitory_neurons': num_inhib,
            'synapse_counts': {}
        }

        # Get synapse counts if available
        try:
            if hasattr(self.network, 'main_forward_synapses'):
                stats['synapse_counts']['excitatory'] = len(self.network.main_forward_synapses.w[:])
            if hasattr(self.network, 'lateral_inhibitory_synapses'):
                stats['synapse_counts']['lateral_inhibitory'] = len(self.network.lateral_inhibitory_synapses.w[:])
            if hasattr(self.network, 'backward_synapses'):
                stats['synapse_counts']['backward'] = len(self.network.backward_synapses.w[:])
        except Exception as e:
            print(f"⚠️  Could not get synapse counts: {e}")

        return stats