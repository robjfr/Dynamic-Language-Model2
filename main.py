#!/usr/bin/env python3
"""
Clean Brian2 HRR Network - Main Entry Point
Pure Brian2 implementation for testing network core functionality
"""

import argparse
import os
import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from network.hrr_network import HRRNetwork
from visualization.plots import NetworkVisualizer
from utils.config import NetworkConfig, ExperimentConfig, get_small_network_config

class Brian2Experiment:
    """Clean Brian2 experiment runner"""

    def __init__(self, network_config=None, experiment_config=None):
        """Initialize experiment"""
        self.network_config = network_config or NetworkConfig()
        self.experiment_config = experiment_config or ExperimentConfig()

        self.network = None
        self.visualizer = NetworkVisualizer()
        self.trial_results = []

        # Create output directory
        os.makedirs(self.experiment_config.output_dir, exist_ok=True)

    def initialize_network(self):
        """Initialize the HRR network"""
        print("🧠 Initializing Clean Brian2 HRR Network...")

        config_dict = self.network_config.to_brian2_dict()
        self.network = HRRNetwork(config_dict)

        print("✅ Network initialization complete")

    def run_single_trial(self, word=None, trial_num=0):
        """Run a single trial"""
        word = word or self.experiment_config.word

        print(f"\n🚀 Running Trial {trial_num + 1}: '{word}'")

        # Run simulation
        results = self.network.run_simulation(
            duration=self.experiment_config.trial_duration_ms,
            word=word
        )

        # Add trial metadata
        results['trial_num'] = trial_num
        results['config'] = {
            'network': self.network_config,
            'experiment': self.experiment_config
        }

        # Get network statistics
        stats = self.network.get_network_statistics()
        results['stats'] = stats

        # Log results
        total_spikes = stats.get('total_spikes', 0)
        repr_rate = stats.get('representation_rate', 0)
        inhib_rate = stats.get('inhibitory_rate', 0)

        print(f"   📊 Results: {total_spikes} total spikes")
        print(f"   📊 Rates: {repr_rate:.2f} Hz (repr), {inhib_rate:.2f} Hz (inhib)")

        if stats.get('weight_stats'):
            ws = stats['weight_stats']
            print(f"   📊 Weights: μ={ws['mean']:.2f}, σ={ws['std']:.2f}, range=[{ws['min']:.2f}, {ws['max']:.2f}]")

        return results

    def run_experiment(self):
        """Run complete experiment"""
        print(f"\n🎯 Starting Clean Brian2 Experiment")
        print(f"   🔧 Network: {self.network_config.num_representation_neurons} repr + {self.network_config.num_inhibitory_neurons} inhib neurons")
        print(f"   🔧 Trials: {self.experiment_config.n_trials}")
        print(f"   🔧 Word: '{self.experiment_config.word}'")

        # Initialize network
        self.initialize_network()

        # Run trials
        for trial in range(self.experiment_config.n_trials):
            try:
                results = self.run_single_trial(trial_num=trial)
                self.trial_results.append(results)

                # Save individual trial plot
                if self.experiment_config.save_plots:
                    plot_path = os.path.join(self.experiment_config.output_dir,
                                           f"trial_{trial+1:03d}.png")
                    self.visualizer.plot_trial_results(results, save_path=plot_path)

            except Exception as e:
                print(f"❌ Trial {trial + 1} failed: {e}")
                import traceback
                traceback.print_exc()
                continue

        # Generate summary
        self.generate_summary()

    def generate_summary(self):
        """Generate experiment summary"""
        if not self.trial_results:
            print("❌ No successful trials to summarize")
            return

        print(f"\n📋 Experiment Summary ({len(self.trial_results)} trials)")

        # Calculate summary statistics
        total_spikes_per_trial = [r.get('stats', {}).get('total_spikes', 0) for r in self.trial_results]
        active_trials = sum(1 for spikes in total_spikes_per_trial if spikes > 0)

        print(f"   ✅ Active trials: {active_trials}/{len(self.trial_results)}")
        print(f"   📊 Spike counts: min={min(total_spikes_per_trial)}, max={max(total_spikes_per_trial)}, mean={sum(total_spikes_per_trial)/len(total_spikes_per_trial):.1f}")

        # Generate comparison plot
        if self.experiment_config.save_plots and len(self.trial_results) > 1:
            comparison_path = os.path.join(self.experiment_config.output_dir, "trial_comparison.png")
            self.visualizer.compare_trials(self.trial_results, save_path=comparison_path)

        # Generate weight analysis
        if self.experiment_config.save_plots and self.trial_results:
            weight_path = os.path.join(self.experiment_config.output_dir, "weight_analysis.png")
            self.visualizer.plot_weight_distribution(self.trial_results[-1], save_path=weight_path)

        print(f"   📁 Results saved in: {self.experiment_config.output_dir}")

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Clean Brian2 HRR Network - Test Core Functionality'
    )
    parser.add_argument(
        '--word',
        type=str,
        default='cat',
        help='Word to simulate (default: cat)'
    )
    parser.add_argument(
        '--trials',
        type=int,
        default=3,
        help='Number of trials (default: 3)'
    )
    parser.add_argument(
        '--small',
        action='store_true',
        help='Use small network for faster testing'
    )
    parser.add_argument(
        '--duration',
        type=int,
        default=1000,
        help='Trial duration in ms (default: 1000)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='results',
        help='Output directory (default: results)'
    )
    parser.add_argument(
        '--no-plots',
        action='store_true',
        help='Disable plot generation'
    )

    args = parser.parse_args()

    # Create configurations
    network_config = get_small_network_config() if args.small else NetworkConfig()
    experiment_config = ExperimentConfig(
        word=args.word,
        n_trials=args.trials,
        trial_duration_ms=args.duration,
        output_dir=args.output,
        save_plots=not args.no_plots
    )

    print("🧠 Clean Brian2 HRR Network")
    print("=" * 50)
    print(f"🎯 Testing core Brian2 functionality")
    print(f"📁 Working directory: {os.getcwd()}")

    try:
        # Run experiment
        experiment = Brian2Experiment(network_config, experiment_config)
        experiment.run_experiment()

        print("\n🎉 Experiment completed successfully!")
        print(f"📊 Check results in: {experiment_config.output_dir}/")

        # Return summary for validation
        return {
            'success': True,
            'trials_completed': len(experiment.trial_results),
            'active_trials': sum(1 for r in experiment.trial_results
                               if r.get('stats', {}).get('total_spikes', 0) > 0),
            'output_dir': experiment_config.output_dir
        }

    except Exception as e:
        print(f"\n❌ Experiment failed: {e}")
        import traceback
        traceback.print_exc()
        return {'success': False, 'error': str(e)}

if __name__ == "__main__":
    result = main()
    exit(0 if result['success'] else 1)