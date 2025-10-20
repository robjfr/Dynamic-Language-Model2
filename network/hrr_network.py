#!/usr/bin/env python3
"""
Pure Brian2 HRR Network Implementation
Clean implementation with universal activity-gated synapses
"""

import numpy as np
import brian2 as b2
from brian2 import *
import matplotlib.pyplot as plt

class HRRNetwork:
    """Clean Brian2 HRR network with universal activity-gated synapses"""

    def __init__(self, config=None):
        """Initialize Brian2 HRR network"""

        # Default configuration (match NEST: 30 neurons per letter × 26 letters = 780)
        self.config = {
            'neurons_per_letter': 80,  # CENTRAL PARAMETER: Change this to experiment with network size
            'num_representation_neurons': 780,  # 30 neurons per letter × 26 letters (updated by neurons_per_letter)
            'num_inhibitory_neurons': 50,
            'simulation_time': 1000,  # ms
            'input_rate': 50,  # Hz

            # Universal synapse parameters
            'taupre': 20*ms,
            'taupost': 20*ms,
            'eta_forward': 0.001,   # Learning rate for competitive STDP - 10x slower for gradual reinforcement
            'eta_backward': 0.01,   # Learning rate for E->I connections (now static)
            'alpha_forward': 0.85,  # Slight depression bias to prevent weight explosion
            'alpha_backward': 2.0,  # Balance for E->I connections (now static)
            'activity_threshold': 0.5,  # Higher threshold requires bursts for potentiation
            'wmax': 20.0,
            'wmin': 0.0,

            # Background Poisson noise parameters
            'background_rate': 0.0*Hz,  # Default: no background noise
            'background_weight': 0.5*nA,  # Weight of background connections
        }

        if config:
            self.config.update(config)

        # Calculate num_representation_neurons based on neurons_per_letter
        self.config['num_representation_neurons'] = self.config['neurons_per_letter'] * 26

        # Set Brian2 preferences
        b2.prefs.codegen.target = 'numpy'
        b2.start_scope()

        self._create_neurons()
        self._initialize_temporal_codes()
        self._create_universal_synapses()
        self._setup_monitoring()
        self._create_network()

        print(f"✅ Created clean Brian2 HRR network")
        print(f"   📊 {self.config['num_representation_neurons']} representation neurons")
        print(f"   📊 {self.config['num_inhibitory_neurons']} inhibitory neurons")
        print(f"   🔗 Universal activity-gated synapses enabled")

    def _create_neurons(self):
        """Create neuron populations"""

        # Neuron model (LIF) with synaptic current decay
        neuron_eqs = '''
        dv/dt = (E_L - v + I_syn * R_m) / tau_m : volt
        dI_syn/dt = -I_syn / tau_syn : amp  # Exponential decay for synaptic currents
        tau_m : second (constant)
        tau_syn : second (constant)
        E_L : volt (constant)
        V_th : volt (constant)
        V_reset : volt (constant)
        R_m : ohm (constant)
        '''

        # Representation neurons (excitatory)
        self.representation_neurons = NeuronGroup(
            self.config['num_representation_neurons'],
            neuron_eqs,
            threshold='v > V_th',
            reset='v = V_reset',
            #method='euler'  # Or 'exponential_euler' for stability
			method='exponential_euler'
        )

        # Inhibitory neurons
        self.inhibitory_neurons = NeuronGroup(
            self.config['num_inhibitory_neurons'],
            neuron_eqs,
            threshold='v > V_th',
            reset='v = V_reset',
            method='euler'
        )

        # Set neuron parameters (tuned for activity)
        # Representation neurons - uniform parameters
        self.representation_neurons.tau_m = 20 * ms
        self.representation_neurons.tau_syn = 5 * ms  # Decay time for I_syn
        self.representation_neurons.E_L = -70 * mV
        self.representation_neurons.V_th = -50 * mV
        self.representation_neurons.V_reset = -70 * mV
        self.representation_neurons.R_m = 100 * Mohm
        self.representation_neurons.I_syn = 0 * amp
        self.representation_neurons.v = -70 * mV + 10 * mV * rand()

        # Inhibitory neurons - graded thresholds for proportional response
        self.inhibitory_neurons.tau_m = 20 * ms
        self.inhibitory_neurons.tau_syn = 5 * ms
        self.inhibitory_neurons.E_L = -70 * mV
        # Graded thresholds: from -30 mV (most sensitive) to -50 mV (least sensitive)
        # Extremely high thresholds for very minimal response, graded across population
        self.inhibitory_neurons.V_th = -30 * mV - (20 * mV * np.arange(self.config['num_inhibitory_neurons']) / self.config['num_inhibitory_neurons'])
        self.inhibitory_neurons.V_reset = -70 * mV
        self.inhibitory_neurons.R_m = 100 * Mohm
        self.inhibitory_neurons.I_syn = 0 * amp
        self.inhibitory_neurons.v = -70 * mV + 10 * mV * rand()

        # Create background Poisson noise generator
        self.background_poisson = PoissonGroup(
            self.config['num_representation_neurons'],
            self.config['background_rate']
        )

    def _initialize_temporal_codes(self):
        """Initialize Johnson & Venayagamoorthy temporal delay codes for letters"""
        print("⏰ Initializing temporal delay codes (Johnson & Venayagamoorthy style)...")

        # Parameters matching NEST implementation
        self.n_input_neurons = 120  # Expanded input pool for polychronous chains
        self.spikes_per_letter = 30  # Reduced spike density for clearer patterns
        self.max_delay = 8.0  # Letter pattern duration in ms

        # Assign exclusive letter groups to representation neurons
        self._assign_exclusive_letter_groups()

        # Create temporal codes for all 26 letters
        import string
        self.letter_temporal_codes = {}
        self.chain_structures = {}

        all_letters = list(string.ascii_lowercase)
        for letter in all_letters:
            if letter not in self.phoneme_to_hidden_group:
                print(f"   ❌ No neuron group assigned for letter '{letter}'")
                continue

            # Get assigned neurons for this letter
            selected_neurons = np.array(self.phoneme_to_hidden_group[letter])
            print(f"   📌 Letter '{letter}': {len(selected_neurons)} neurons from exclusive group")

            # Generate parallel polychronous chains with 5 neurons each (established working size)
            neurons_per_chain = 5  # Fixed size - proven to work well for timing
            chains_per_letter = len(selected_neurons) // neurons_per_chain
            all_delays = []
            all_neurons = []
            letter_chains = []

            print(f"   🔍 DEBUG: Letter '{letter}' has {len(selected_neurons)} neurons total")
            print(f"   🔍 DEBUG: {chains_per_letter} chains, {neurons_per_chain} neurons per chain")
            print(f"   🔍 DEBUG: Selected neurons range: {np.min(selected_neurons)} to {np.max(selected_neurons)}")

            for chain_idx in range(chains_per_letter):
                # Each chain starts with slight offset for parallel operation
                # Keep offset small regardless of number of chains (0.0-0.5ms range)
                chain_start_offset = (chain_idx % 6) * 0.1  # Cycle through 0.0-0.5ms offsets

                # Select neurons for this chain
                chain_start = chain_idx * neurons_per_chain
                chain_end = min(chain_start + neurons_per_chain, len(selected_neurons))
                chain_neurons = selected_neurons[chain_start:chain_end].copy()

                print(f"     🔗 Chain {chain_idx}: neurons {chain_start}-{chain_end-1} = {len(chain_neurons)} neurons")
                if len(chain_neurons) > 0:
                    print(f"        Neuron IDs: {chain_neurons[:3]}...{chain_neurons[-3:] if len(chain_neurons) > 3 else chain_neurons}")
                else:
                    print(f"        ⚠️ EMPTY CHAIN! No neurons assigned")

                # Generate random spike times within 8ms window
                letter_num = ord(letter.lower()) - ord('a')
                unique_seed = (letter_num * 7 + chain_idx * 13) % 10000
                np.random.seed(unique_seed)

                chain_delays = []
                for spike_idx in range(len(chain_neurons)):
                    if spike_idx == 0:
                        # First neuron starts near beginning with small random offset
                        random_offset = np.random.uniform(0, 1.0)  # 0-1ms random start
                        chain_delays.append(chain_start_offset + random_offset)
                    else:
                        # Each subsequent neuron gets random time within 8ms window
                        random_time = np.random.uniform(0.5, 7.5)  # Random time 0.5-7.5ms
                        chain_delays.append(chain_start_offset + random_time)

                chain_delays = np.array(chain_delays)

                # Store chain information
                letter_chains.append({
                    'neurons': chain_neurons,
                    'delays': chain_delays,
                    'chain_idx': chain_idx
                })

                all_delays.extend(chain_delays)
                all_neurons.extend(chain_neurons)

            # Store temporal code for this letter
            self.letter_temporal_codes[letter] = {
                'neurons': np.array(all_neurons),
                'delays': np.array(all_delays),
                'chains': letter_chains,
                'duration': 8.0  # ms
            }

            print(f"   ✅ FINAL: Letter '{letter}' has {len(all_neurons)} total spike neurons")
            print(f"        Expected: 30, Actual: {len(all_neurons)}")
            if len(all_neurons) > 0:
                print(f"        Neuron range: {np.min(all_neurons)} to {np.max(all_neurons)}")
                print(f"        Unique neurons: {len(np.unique(all_neurons))} (should match total)")
            else:
                print(f"        ⚠️ NO NEURONS ASSIGNED TO LETTER '{letter}'!")

            self.chain_structures[letter] = letter_chains

            if len(all_delays) > 0:
                duration_span = np.max(all_delays) - np.min(all_delays)
                print(f"      Chains: {len(letter_chains)}, Total spikes: {len(all_delays)}, "
                      f"Duration: {duration_span:.1f}ms")
            else:
                print(f"      Chains: {len(letter_chains)}, Total spikes: 0, Duration: 0.0ms")

        print(f"✅ Created temporal codes for {len(self.letter_temporal_codes)} letters")

    def _assign_exclusive_letter_groups(self):
        """Assign exclusive neuron groups for all 26 letters"""
        neurons_per_letter = self.config['neurons_per_letter']
        print(f"🎯 Assigning exclusive neuron groups for all 26 letters ({neurons_per_letter} neurons each)...")

        import string
        all_letters = list(string.ascii_lowercase)

        self.phoneme_to_hidden_group = {}
        neuron_start = 0

        for letter in all_letters:
            # Assign neurons per letter based on configuration
            letter_neurons = list(range(neuron_start, neuron_start + neurons_per_letter))
            self.phoneme_to_hidden_group[letter] = letter_neurons
            neuron_start += neurons_per_letter

        print(f"✅ Exclusive letter assignments: {len(self.phoneme_to_hidden_group)} letters")
        print(f"   Exactly: {neurons_per_letter} neurons per letter")
        print(f"   Total assigned: {neuron_start}/{self.config['num_representation_neurons']} neurons")

    def _create_universal_synapses(self):
        """Create universal activity-gated synapses with multiple delays for competitive STDP"""

        # Multiple-delay synapse model with burst-detection STDP
        multiple_delay_synapse_eqs = '''
        w : 1
        dApre/dt = -Apre/taupre : 1 (event-driven)
        dApost/dt = -Apost/taupost : 1 (event-driven)
        taupre : second (constant)
        taupost : second (constant)
        eta_eff : 1 (constant)
        alpha_eff : 1 (constant)
        activity_threshold : 1 (constant)
        wmax : 1 (constant)
        wmin : 1 (constant)
		target_weight_sum : 1 (constant)  # e.g., 5.0 (total w per post neuron), Grok, cap to prevent runaway
        '''

        # Create multiple synapse groups with different delays (competitive STDP)
        # This implements the multi-delay approach from NEST
        delays_ms = [1, 3, 5, 8, 10, 12, 15]  # Key delays for polychronous groups
        self.forward_synapses = []

        for delay_ms in delays_ms:
            # Create separate synapse group for each delay
            synapses = Synapses(
                self.representation_neurons,
                self.representation_neurons,
                model=multiple_delay_synapse_eqs,
                on_pre='''
                Apre += 1
                w = clip(w - alpha_eff * eta_eff * Apost * int(Apost > activity_threshold), wmin, wmax)
                I_syn_post += w * nA
                ''',
                on_post='''
                Apost += 1
                w = clip(w + eta_eff * Apre * int(Apre > activity_threshold), wmin, wmax)
                ''',
                delay=delay_ms*ms,  # Set delay for this synapse group
                method='euler'
            )

            # Connect all-to-all for full polychronous potential (activity now controlled by current decay)
            #synapses.connect()  # All-to-all connectivity for each delay group
			# All-to-all still too much. Back to percentage connection. 70% too much. 50% works.
            #synapses.connect(p=0.6)  # 50% sparse -  connectivity for each delay group
            #synapses.connect(p=0.02)  # Increased for prediction: 2% per delay group for total ~14% across 7 groups
            #synapses.connect(p=0.1)  # Previous value
            #synapses.connect(p=0.15)  # Increased to 15% to balance lateral inhibition potentiation
            synapses.connect(p=0.40)  # 15% was better. But still not conquering inhibition. How much can it take?

            # Set competitive STDP parameters
            synapses.taupre = self.config['taupre']
            synapses.taupost = self.config['taupost']
            synapses.eta_eff = self.config['eta_forward']
            synapses.alpha_eff = self.config['alpha_forward']
            synapses.activity_threshold = self.config['activity_threshold']
            synapses.wmax = self.config['wmax']
            synapses.wmin = self.config['wmin']
            synapses.target_weight_sum = 5.0  # Target total incoming weight per postsynaptic neuron
            synapses.w = 1e-4  # Low baseline prevents early propagation - uniform initial weights

            self.forward_synapses.append(synapses)

        print(f"   🔗 Created {len(delays_ms)} synapse groups with delays: {delays_ms}ms")
        total_synapses = sum(len(syn) for syn in self.forward_synapses)
        print(f"   🔗 Total forward synapses: {total_synapses}")

        # For compatibility, use the first synapse group for weight monitoring
        self.main_forward_synapses = self.forward_synapses[0]

        # Backward connections: representation → inhibitory (static weights)
        self.backward_synapses = Synapses(
            self.representation_neurons,
            self.inhibitory_neurons,
            'w : 1',
            on_pre='I_syn_post += w * nA',
            method='euler'
        )

        self.backward_synapses.connect(p=0.4)  # Good connectivity for flexibility
        self.backward_synapses.w = 'rand() * 0.03 + 0.01'  # Very weak: 0.01-0.04 nA for minimal single-spike response

        # Global inhibitory feedback: inhibitory → representation (subset connectivity with graded weights)
        self.global_inhibitory_synapses = Synapses(
            self.inhibitory_neurons,
            self.representation_neurons,
            'w : 1',
            on_pre='I_syn_post -= w * nA'
        )

        # Connect with good coverage for flexibility - graded response via varied thresholds
        self.global_inhibitory_synapses.connect(p=0.3)  # Good connectivity - response controlled by neuron thresholds
        self.global_inhibitory_synapses.w = 'rand() * 0.3 + 0.1'  # Weak inhibition: 0.1-0.4 nA for burst control without crushing input

        # Lateral inhibition: representation → representation (Full Vogels STDP with depression)
        # TOGGLE: Set to True for potentiation+depression, False for depression only
        USE_VOGELS_POTENTIATION = True  # ON: Potentiation controls same-letter explosion, balanced by increased E→E connectivity 

        vogels_eqs = '''
        w : 1
        dApre/dt = -Apre/taupre : 1 (event-driven)
        dApost/dt = -Apost/taupost : 1 (event-driven)
        dApre_fast/dt = -Apre_fast/tau_fast : 1 (event-driven)
        dApost_fast/dt = -Apost_fast/tau_fast : 1 (event-driven)
        taupre : second (constant)
        taupost : second (constant)
        tau_fast : second (constant)
        eta : 1 (constant)
        eta_pot : 1 (constant)
        alpha : 1 (constant)
        rho : Hz (constant)
        activity_threshold : 1 (constant)
        '''

        if USE_VOGELS_POTENTIATION:
            # Full Vogels: Potentiation (fast traces) + Depression (slow traces)
            lateral_on_pre = '''
            Apre += 1
            Apre_fast += 1
            w = clip(w + eta_pot * Apost_fast * int(Apost_fast > 0.01) * int(Apre_fast > 0.01) - eta * alpha * int(Apost > activity_threshold) * int(Apre > activity_threshold), 0, inf)
            I_syn_post -= w * nA
            '''
            lateral_on_post = '''
            Apost += 1
            Apost_fast += 1
            w = clip(w + eta_pot * Apre_fast * int(Apre_fast > 0.01) * int(Apost_fast > 0.01) - eta * alpha * int(Apre > activity_threshold) * int(Apost > activity_threshold), 0, inf)
            '''
        else:
            # Depression only: No potentiation term
            lateral_on_pre = '''
            Apre += 1
            Apre_fast += 1
            w = clip(w - eta * alpha * int(Apost > activity_threshold) * int(Apre > activity_threshold), 0, inf)
            I_syn_post -= w * nA
            '''
            lateral_on_post = '''
            Apost += 1
            Apost_fast += 1
            w = clip(w - eta * alpha * int(Apre > activity_threshold) * int(Apost > activity_threshold), 0, inf)
            '''

        self.lateral_inhibitory_synapses = Synapses(
            self.representation_neurons,
            self.representation_neurons,
            model=vogels_eqs,
            on_pre=lateral_on_pre,
            on_post=lateral_on_post
        )

        # All-to-all lateral inhibition with Vogels-type weights
        self.lateral_inhibitory_synapses.connect('i != j')  # Connect all-to-all except self-connections

        # Initialize Vogels STDP parameters
        self.lateral_inhibitory_synapses.taupre = 15*ms  # Slow traces for depression
        self.lateral_inhibitory_synapses.taupost = 15*ms
        #self.lateral_inhibitory_synapses.taupre = 10*ms  # Try to make sequence pattern tighter.
        #self.lateral_inhibitory_synapses.taupost = 10*ms
        self.lateral_inhibitory_synapses.tau_fast = 5*ms  # Fast traces for potentiation
        #self.lateral_inhibitory_synapses.eta = 0.002  # Learning rate for inhibitory STDP (depression)
        #self.lateral_inhibitory_synapses.eta = 0.004  # Double inhibitory learn rate to differentiate better
        self.lateral_inhibitory_synapses.eta = 0.008  # Double again
        #self.lateral_inhibitory_synapses.eta_pot = 0.010  # Potentiation learning rate (5x stronger)
        #self.lateral_inhibitory_synapses.eta_pot = 0.020  # Potentiation learning rate (5x stronger)
        self.lateral_inhibitory_synapses.eta_pot = 0.040  # Doubled again. Potentiation learning rate (5x stronger)
        self.lateral_inhibitory_synapses.alpha = 2.0  # Asymmetry parameter for depression
        self.lateral_inhibitory_synapses.rho = 10*Hz  # Target firing rate for depression baseline
        self.lateral_inhibitory_synapses.activity_threshold = self.config['activity_threshold']  # Same as excitatory
        #self.lateral_inhibitory_synapses.w = 0.015  # Higher baseline for better hole contrast (15 pA)
        #self.lateral_inhibitory_synapses.w = 0.060 # Trying to find how much lateral inhibtion to chain sequence
        self.lateral_inhibitory_synapses.w = 0.16 # Trying to find how much lateral inhibtion to chain sequence

        print(f"   🔗 {total_synapses} forward synapses (competitive multi-delay STDP)")
        print(f"   🔗 {len(self.backward_synapses)} backward synapses (static E->I)")
        print(f"   🔗 {len(self.global_inhibitory_synapses)} global inhibitory synapses (subset, graded)")
        print(f"   🔗 {len(self.lateral_inhibitory_synapses)} lateral inhibitory synapses (all-to-all Vogels)")

        # Create background Poisson connections (one-to-one mapping)
        self.background_synapses = Synapses(
            self.background_poisson,
            self.representation_neurons,
            on_pre='I_syn_post += 0.5*nA'
        )
        self.background_synapses.connect(j='i')  # One-to-one connection

        print(f"   🔗 {len(self.background_synapses)} background Poisson connections")

    def _setup_monitoring(self):
        """Setup spike and weight monitoring"""

        # Spike monitors
        self.repr_spikes = SpikeMonitor(self.representation_neurons)
        self.inhib_spikes = SpikeMonitor(self.inhibitory_neurons)

        # Weight monitors (sample subset)
        sample_indices = np.random.choice(len(self.main_forward_synapses),
                                        min(100, len(self.main_forward_synapses)),
                                        replace=False)
        self.weight_monitor = StateMonitor(self.main_forward_synapses, 'w',
                                         record=sample_indices)

    def _create_network(self):
        """Create the Brian2 network once during initialization"""
        network_objects = [
            self.representation_neurons, self.inhibitory_neurons,
            self.background_poisson, self.background_synapses,
            self.backward_synapses,
            self.global_inhibitory_synapses, self.lateral_inhibitory_synapses,
            self.repr_spikes, self.inhib_spikes, self.weight_monitor
        ]
        # Add all forward synapse groups
        network_objects.extend(self.forward_synapses)

        # TOGGLE: Set to True to enable homeostatic normalization, False to disable
        USE_HOMEOSTATIC_NORMALIZATION = True 

        if USE_HOMEOSTATIC_NORMALIZATION:
            # Add homeostatic normalization operation
            self._create_homeostatic_normalization()
            network_objects.append(self.homeostatic_operation)
        else:
            print(f"   ⚠️  Homeostatic normalization DISABLED")

        self.network = Network(network_objects)
        self.simulation_time = 0*ms  # Track total simulation time

    def _create_homeostatic_normalization(self):
        """Create a network operation for homeostatic weight normalization - OPTIMIZED"""

        # Target total incoming weight per postsynaptic neuron
        target_sum = 5.0  # Match target_weight_sum parameter

        @network_operation(dt=10*ms)  # Run every 10ms
        def normalize_excitatory_weights():
            """Vectorized multiplicative normalization across all delay groups"""

            num_neurons = self.config['num_representation_neurons']

            # Calculate total incoming weight for each postsynaptic neuron
            # OPTIMIZED: Use vectorized operations instead of Python loops
            total_incoming = np.zeros(num_neurons)

            for syn_group in self.forward_synapses:
                j_indices = syn_group.j[:]  # Postsynaptic neurons
                weights = syn_group.w[:]

                # OPTIMIZED: Use np.bincount for fast accumulation
                np.add.at(total_incoming, j_indices, weights)

            # OPTIMIZED: Calculate scale factors for all neurons at once
            scale_factors = np.ones(num_neurons)
            mask = total_incoming > target_sum
            scale_factors[mask] = target_sum / total_incoming[mask]

            # Apply multiplicative normalization to each synapse group
            for syn_group in self.forward_synapses:
                j_indices = syn_group.j[:]

                # OPTIMIZED: Vectorized weight scaling - no loops!
                syn_group.w[:] = syn_group.w[:] * scale_factors[j_indices]

        self.homeostatic_operation = normalize_excitatory_weights
        print(f"   🏠 Homeostatic normalization enabled (target sum: {target_sum} nA, period: 10ms, OPTIMIZED)")

    def add_input_stimulus(self, pattern_neurons, rate=50*Hz, duration=100*ms, start_time=0*ms):
        """Add input stimulus to specific neurons - creates new stimulus objects each time"""

        # Remove previous stimulus objects if they exist
        if hasattr(self, 'input_group'):
            self.network.remove(self.input_group)
        if hasattr(self, 'input_synapses'):
            self.network.remove(self.input_synapses)

        # Create new stimulus objects
        self.input_group = PoissonGroup(len(pattern_neurons), rate)
        self.input_synapses = Synapses(self.input_group,
                                     self.representation_neurons,
                                     on_pre='I_syn_post += 1*nA')

        # Connect input to specific neurons
        self.input_synapses.connect(i=range(len(pattern_neurons)), j=pattern_neurons)

        # Time the stimulus relative to current simulation time
        absolute_start = self.simulation_time + start_time
        absolute_end = absolute_start + duration
        self.input_group.active = f'int(t >= {absolute_start}) * int(t < {absolute_end})'

        # Add to network
        self.network.add(self.input_group)
        self.network.add(self.input_synapses)

        print(f"   ⚡ Added input stimulus to {len(pattern_neurons)} neurons")
        print(f"   ⚡ Rate: {rate}, Duration: {duration}, Start: {absolute_start}")
        return self.input_group

    def add_temporal_stimulus(self, temporal_pattern, start_time=0*ms):
        """Add temporal stimulus with precise spike timing"""

        # Remove previous stimulus objects if they exist
        if hasattr(self, 'input_group'):
            self.network.remove(self.input_group)
        if hasattr(self, 'input_synapses'):
            self.network.remove(self.input_synapses)

        # Extract neurons and timing from temporal pattern
        spike_neurons = np.array(temporal_pattern['neurons'])
        spike_times = np.array(temporal_pattern['delays']) * ms

        # Adjust timing relative to current simulation time
        absolute_start = self.simulation_time + start_time
        absolute_spike_times = spike_times + absolute_start

        print(f"   🔗 Creating temporal stimulus: {len(spike_neurons)} spikes")
        print(f"   ⏰ Timing: {np.min(spike_times)} to {np.max(spike_times)}")
        print(f"   🕐 Absolute timing: {absolute_start} to {absolute_start + np.max(spike_times)}")

        # DEBUG: Show distribution of spike times
        print(f"   🔍 DEBUG: First 20 spike times: {spike_times[:20]}")
        print(f"   🔍 DEBUG: First 20 neuron IDs: {spike_neurons[:20]}")
        # Check for duplicates
        unique_times = len(np.unique(spike_times))
        print(f"   🔍 DEBUG: Unique spike times: {unique_times} out of {len(spike_times)} total")

        # Create SpikeGeneratorGroup with precise timing
        spike_indices = np.arange(len(spike_neurons))  # One spike per generator
        spike_times_array = absolute_spike_times

        self.input_group = SpikeGeneratorGroup(
            len(spike_neurons),
            spike_indices,
            spike_times_array
        )

        # Create synapses from spike generators to representation neurons
        self.input_synapses = Synapses(
            self.input_group,
            self.representation_neurons,
            #on_pre='I_syn_post += 0.225*nA'  # Original: 400 pA input current
            #on_pre='I_syn_post += 5.0*nA'  # Was boosted for 30 neurons/letter
            on_pre='I_syn_post += 12.0*nA'  # Scaled up for 80 neurons/letter with strong lateral inhibition
        )

        # Connect each spike generator to its corresponding representation neuron
        self.input_synapses.connect(i=spike_indices, j=spike_neurons)

        # Add to network
        self.network.add(self.input_group)
        self.network.add(self.input_synapses)

        print(f"   ⚡ Added temporal stimulus: {len(spike_neurons)} precisely timed spikes")
        return self.input_group

    def generate_word_pattern(self, word):
        """Generate temporal pattern for a word using Johnson & Venayagamoorthy encoding"""
        # Extract unique letters from word
        unique_letters = sorted(set(word.lower()))

        # Collect temporal patterns for all letters in the word
        word_temporal_pattern = {
            'neurons': [],
            'delays': [],
            'letter_positions': []
        }

        letter_duration = 10.0  # ms per letter (8ms pattern + 2ms gap)

        for position, letter in enumerate(word.lower()):
            if letter not in self.letter_temporal_codes:
                print(f"   ⚠️ No temporal code for letter '{letter}', skipping")
                continue

            letter_code = self.letter_temporal_codes[letter]

            # Add time offset for letter position in word
            time_offset = position * letter_duration

            # Add neurons and delays for this letter
            word_temporal_pattern['neurons'].extend(letter_code['neurons'])
            adjusted_delays = letter_code['delays'] + time_offset
            word_temporal_pattern['delays'].extend(adjusted_delays)
            word_temporal_pattern['letter_positions'].extend([position] * len(letter_code['neurons']))

        print(f"   📝 Word '{word}': {len(unique_letters)} letters, {len(word_temporal_pattern['neurons'])} total spikes")
        print(f"      Duration: {len(word) * letter_duration}ms")

        return word_temporal_pattern

    def set_background_rate(self, rate):
        """Update the background Poisson firing rate"""
        if isinstance(rate, (int, float)):
            rate = rate * Hz
        self.config['background_rate'] = rate
        self.background_poisson.rates = rate
        print(f"🔍 Background Poisson rate set to {rate}")

    def run_simulation(self, duration=None, word=None):
        """Run the Brian2 simulation - reuses existing network"""

        if duration is None:
            duration = self.config['simulation_time']*ms
        elif isinstance(duration, (int, float)):
            duration = duration*ms

        print(f"🚀 Running clean Brian2 simulation for {duration}...")
        print(f"   🕐 Current simulation time: {self.simulation_time}")

        # Add word stimulus if provided
        if word:
            temporal_pattern = self.generate_word_pattern(word)
            self.add_temporal_stimulus(temporal_pattern, start_time=0*ms)

        # Run the existing network for the specified duration
        self.network.run(duration)

        # Add inter-trial interval (100ms settling time)
        inter_trial_interval = 100*ms
        self.network.run(inter_trial_interval)

        # Update total simulation time
        self.simulation_time += duration + inter_trial_interval

        print("✅ Simulation completed!")
        print(f"   🕐 Total simulation time: {self.simulation_time}")

        # Analyze results (get spikes from the entire simulation)
        total_repr_spikes = len(self.repr_spikes.t)
        total_inhib_spikes = len(self.inhib_spikes.t)

        print(f"📊 Results: {total_repr_spikes} repr spikes, {total_inhib_spikes} inhib spikes")

        return {
            'repr_spikes': self.repr_spikes,
            'inhib_spikes': self.inhib_spikes,
            'weights': self.weight_monitor,
            'forward_synapses': self.main_forward_synapses,
            'lateral_synapses': self.lateral_inhibitory_synapses,
            'duration': duration,
            'word': word,
            'total_spikes': total_repr_spikes + total_inhib_spikes,
            'simulation_time': self.simulation_time
        }

    def get_network_statistics(self):
        """Get comprehensive network statistics"""
        if not hasattr(self, 'repr_spikes'):
            return {}

        total_repr_spikes = len(self.repr_spikes.t)
        total_inhib_spikes = len(self.inhib_spikes.t)
        duration_s = float(self.config['simulation_time']) / 1000

        stats = {
            'representation_spikes': total_repr_spikes,
            'inhibitory_spikes': total_inhib_spikes,
            'total_spikes': total_repr_spikes + total_inhib_spikes,
            'representation_rate': total_repr_spikes / duration_s / self.config['num_representation_neurons'],
            'inhibitory_rate': total_inhib_spikes / duration_s / self.config['num_inhibitory_neurons'],
            'network_active': total_repr_spikes > 0
        }

        # Weight statistics
        if hasattr(self, 'weight_monitor') and self.weight_monitor.w.shape[1] > 0:
            final_weights = self.weight_monitor.w[:, -1]
            stats['weight_stats'] = {
                'mean': np.mean(final_weights),
                'std': np.std(final_weights),
                'min': np.min(final_weights),
                'max': np.max(final_weights)
            }

        return stats

    def reset_network(self):
        """Reset network state"""
        print("🔄 Resetting clean Brian2 network...")
        b2.start_scope()  # Reset Brian2 state
        self._create_neurons()
        self._create_universal_synapses()
        self._setup_monitoring()
        print("✅ Network reset complete")

    def save_weights(self, filepath):
        """Save network weights to file"""
        import pickle

        print(f"💾 Saving network weights to {filepath}...")

        weights_data = {
            'config': self.config,
            'simulation_time': float(self.simulation_time / ms),
            'lateral_inhibitory': {
                'i': self.lateral_inhibitory_synapses.i[:],
                'j': self.lateral_inhibitory_synapses.j[:],
                'w': self.lateral_inhibitory_synapses.w[:]
            },
            'backward': {
                'i': self.backward_synapses.i[:],
                'j': self.backward_synapses.j[:],
                'w': self.backward_synapses.w[:]
            },
            'global_inhibitory': {
                'i': self.global_inhibitory_synapses.i[:],
                'j': self.global_inhibitory_synapses.j[:],
                'w': self.global_inhibitory_synapses.w[:]
            }
        }

        # Save forward synapses (multiple delay groups)
        weights_data['forward_synapses'] = []
        for idx, syn in enumerate(self.forward_synapses):
            if len(syn) > 0:
                weights_data['forward_synapses'].append({
                    'delay_idx': idx,
                    'i': syn.i[:],
                    'j': syn.j[:],
                    'w': syn.w[:]
                })

        with open(filepath, 'wb') as f:
            pickle.dump(weights_data, f)

        print(f"✅ Saved weights:")
        print(f"   📊 Lateral inhibitory: {len(weights_data['lateral_inhibitory']['w'])} connections")
        print(f"   📊 Backward: {len(weights_data['backward']['w'])} connections")
        print(f"   📊 Global inhibitory: {len(weights_data['global_inhibitory']['w'])} connections")
        print(f"   📊 Forward synapse groups: {len(weights_data['forward_synapses'])}")
        print(f"   🕐 Simulation time: {weights_data['simulation_time']:.1f} ms")

    def load_weights(self, filepath):
        """Load network weights from file"""
        import pickle

        print(f"📂 Loading network weights from {filepath}...")

        with open(filepath, 'rb') as f:
            weights_data = pickle.load(f)

        # Restore lateral inhibitory weights
        lateral_w = weights_data['lateral_inhibitory']['w']
        print(f"   🔍 Loaded lateral weights: min={np.min(lateral_w):.6f}, max={np.max(lateral_w):.6f}, mean={np.mean(lateral_w):.6f}")
        self.lateral_inhibitory_synapses.w[:] = lateral_w
        print(f"   🔍 After assignment: min={np.min(self.lateral_inhibitory_synapses.w[:]):.6f}, max={np.max(self.lateral_inhibitory_synapses.w[:]):.6f}")

        # Restore backward weights
        backward_w = weights_data['backward']['w']
        self.backward_synapses.w[:] = backward_w

        # Restore global inhibitory weights
        global_w = weights_data['global_inhibitory']['w']
        self.global_inhibitory_synapses.w[:] = global_w

        # Restore forward synapse weights
        for syn_data in weights_data['forward_synapses']:
            delay_idx = syn_data['delay_idx']
            if delay_idx < len(self.forward_synapses):
                syn_w = syn_data['w']
                print(f"   🔍 Loading forward synapse group {delay_idx}: min={np.min(syn_w):.6f}, max={np.max(syn_w):.6f}")
                self.forward_synapses[delay_idx].w[:] = syn_w

        print(f"✅ Loaded weights:")
        print(f"   📊 Lateral inhibitory: {len(lateral_w)} connections")
        print(f"   📊 Backward: {len(backward_w)} connections")
        print(f"   📊 Global inhibitory: {len(global_w)} connections")
        print(f"   📊 Forward synapse groups: {len(weights_data['forward_synapses'])}")
        print(f"   🕐 Original simulation time: {weights_data['simulation_time']:.1f} ms")
