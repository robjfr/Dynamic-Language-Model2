#!/usr/bin/env python3
"""
Train Brian2 HRR Network on Tiny Shakespeare Corpus

This standalone script trains the network on Shakespeare sentences,
removing speaker labels and training on the dialogue text only.
"""

import sys
import re
import string
import argparse
import numpy as np
from datasets import load_dataset

# Add path to access network modules
sys.path.insert(0, '/Users/rob/Dropbox/workProjects/neurosymbolic-code/neural_simulation_brian2')

from network.brian2_inhib_network import HRRNetwork


class ShakespeareTrainer:
    """Trains Brian2 network on Shakespeare corpus"""

    def __init__(self, max_sentences=500, trials_per_sentence=3):
        """
        Args:
            max_sentences: Maximum number of sentences to use for training
            trials_per_sentence: Number of times to present each sentence
        """
        self.max_sentences = max_sentences
        self.trials_per_sentence = trials_per_sentence
        self.sentences = []

    def load_shakespeare_corpus(self):
        """Load and preprocess Tiny Shakespeare dataset"""
        print("=" * 80)
        print("📚 Loading Tiny Shakespeare Corpus...")
        print("=" * 80)

        try:
            # Load dataset
            dataset = load_dataset("tiny_shakespeare", split="train", trust_remote_code=True)
            text_data = "".join([sample["text"] for sample in dataset])

            print(f"✅ Loaded {len(text_data)} characters from corpus")

            # Extract sentences without speaker labels
            sentences = self._extract_sentences(text_data)

            # Limit to max_sentences
            self.sentences = sentences[:self.max_sentences]

            print(f"✅ Extracted {len(self.sentences)} sentences for training")
            print(f"\n📝 Sample sentences:")
            for i, sentence in enumerate(self.sentences[:5]):
                print(f"   {i+1}. {sentence}")

            return self.sentences

        except Exception as e:
            print(f"❌ Error loading Shakespeare data: {e}")
            print("📚 Using fallback sentences...")

            # Fallback to classic quotes
            self.sentences = [
                "to be or not to be that is the question",
                "whether tis nobler in the mind to suffer",
                "the slings and arrows of outrageous fortune",
                "or to take arms against a sea of troubles",
                "and by opposing end them",
                "to die to sleep no more",
                "and by a sleep to say we end",
                "the heartache and the thousand natural shocks",
                "that flesh is heir to tis a consummation",
                "devoutly to be wished",
                "to die to sleep to sleep perchance to dream",
                "ay there is the rub",
                "for in that sleep of death what dreams may come",
                "when we have shuffled off this mortal coil",
                "must give us pause"
            ]

            return self.sentences

    def _extract_sentences(self, text):
        """Extract sentences from Shakespeare text, removing speaker labels"""

        # Split text into lines
        lines = text.split('\n')

        sentences = []
        current_sentence = []

        for line in lines:
            # Skip empty lines
            if not line.strip():
                continue

            # Remove speaker labels (all caps followed by colon or period)
            # Examples: "HAMLET:", "ROMEO.", "First Citizen:"
            line = re.sub(r'^[A-Z][A-Z\s]+[:.]\s*', '', line)
            line = re.sub(r'^\w+:\s*', '', line)  # Catch "Character:" pattern

            # Skip stage directions (text in brackets)
            if re.match(r'^\[.*\]$', line.strip()) or re.match(r'^<.*>$', line.strip()):
                continue

            # Convert to lowercase
            line = line.lower().strip()

            # Filter to only letters and spaces
            filtered_line = ''.join(ch for ch in line if ch in string.ascii_lowercase + ' ')
            filtered_line = ' '.join(filtered_line.split())  # Clean whitespace

            if not filtered_line:
                continue

            # Add to current sentence
            current_sentence.append(filtered_line)

            # Check for sentence endings
            if line.endswith('.') or line.endswith('?') or line.endswith('!'):
                # Join and add complete sentence
                full_sentence = ' '.join(current_sentence)

                # Only keep sentences of reasonable length (5-100 characters)
                if 5 <= len(full_sentence) <= 100:
                    sentences.append(full_sentence)

                # Reset for next sentence
                current_sentence = []

        # Add any remaining incomplete sentence
        if current_sentence:
            full_sentence = ' '.join(current_sentence)
            if 5 <= len(full_sentence) <= 100:
                sentences.append(full_sentence)

        return sentences

    def train_network(self, network, output_filename=None):
        """Train the network on Shakespeare sentences"""
        print("\n" + "=" * 80)
        print("🎓 Starting Shakespeare Training")
        print("=" * 80)
        print(f"   Sentences: {len(self.sentences)}")
        print(f"   Trials per sentence: {self.trials_per_sentence}")
        print(f"   Total trials: {len(self.sentences) * self.trials_per_sentence}")
        print("=" * 80)

        total_trials = len(self.sentences) * self.trials_per_sentence
        trial_num = 0

        # Track progress
        sentence_stats = []

        for sentence_idx, sentence in enumerate(self.sentences):
            print(f"\n📝 Sentence {sentence_idx + 1}/{len(self.sentences)}: '{sentence}'")

            sentence_spikes = []

            # Present each sentence multiple times
            for trial_repeat in range(self.trials_per_sentence):
                trial_num += 1

                print(f"   Trial {trial_num}/{total_trials} (repeat {trial_repeat + 1}/{self.trials_per_sentence})")

                # Run simulation for this sentence
                results = network.run_simulation(duration=300, word=sentence)

                # Collect statistics
                repr_spikes = len(results['repr_spikes'].t)
                inhib_spikes = len(results['inhib_spikes'].t)

                sentence_spikes.append({
                    'trial': trial_num,
                    'repeat': trial_repeat + 1,
                    'repr_spikes': repr_spikes,
                    'inhib_spikes': inhib_spikes
                })

                print(f"      ✅ Trial {trial_num} complete: {repr_spikes} repr spikes, {inhib_spikes} inhib spikes")

            # Sentence summary
            avg_repr = np.mean([s['repr_spikes'] for s in sentence_spikes])
            avg_inhib = np.mean([s['inhib_spikes'] for s in sentence_spikes])

            sentence_stats.append({
                'sentence': sentence,
                'trials': sentence_spikes,
                'avg_repr_spikes': avg_repr,
                'avg_inhib_spikes': avg_inhib
            })

            print(f"   📊 Sentence complete - Avg: {avg_repr:.1f} repr spikes, {avg_inhib:.1f} inhib spikes")

            # Save checkpoint every 50 sentences
            if (sentence_idx + 1) % 50 == 0 and output_filename:
                checkpoint_filename = output_filename.replace('.pkl', f'_checkpoint_{sentence_idx + 1}.pkl')
                network.save_weights(checkpoint_filename)
                print(f"   💾 Checkpoint saved: {checkpoint_filename}")

        # Training complete
        print("\n" + "=" * 80)
        print("🎉 Training Complete!")
        print("=" * 80)
        print(f"   Total trials: {trial_num}")
        print(f"   Sentences trained: {len(self.sentences)}")

        # Overall statistics
        all_repr_spikes = [s['avg_repr_spikes'] for s in sentence_stats]
        all_inhib_spikes = [s['avg_inhib_spikes'] for s in sentence_stats]

        print(f"\n📊 Overall Statistics:")
        print(f"   Repr spikes - mean: {np.mean(all_repr_spikes):.1f}, std: {np.std(all_repr_spikes):.1f}")
        print(f"   Inhib spikes - mean: {np.mean(all_inhib_spikes):.1f}, std: {np.std(all_inhib_spikes):.1f}")

        # Save final weights
        if output_filename:
            print(f"\n💾 Saving trained network weights to: {output_filename}")
            network.save_weights(output_filename)
            print(f"✅ Weights saved successfully!")

        return sentence_stats


def main():
    """Main training function"""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(description='Train Brian2 HRR Network on Tiny Shakespeare')
    parser.add_argument('--sentences', type=int, default=200,
                        help='Number of sentences to train on (default: 200)')
    parser.add_argument('--trials', type=int, default=3,
                        help='Number of trials per sentence (default: 3)')
    parser.add_argument('--output', type=str, default='shakespeare_trained_network.pkl',
                        help='Output filename for trained weights (default: shakespeare_trained_network.pkl)')
    args = parser.parse_args()

    print("=" * 80)
    print("🎭 Brian2 Shakespeare Training Script")
    print("=" * 80)
    print(f"⚙️  Configuration:")
    print(f"   Sentences: {args.sentences}")
    print(f"   Trials per sentence: {args.trials}")
    print(f"   Total training trials: {args.sentences * args.trials}")
    print(f"   Output file: {args.output}")
    print("=" * 80)

    # Create trainer
    trainer = ShakespeareTrainer(
        max_sentences=args.sentences,
        trials_per_sentence=args.trials
    )

    # Load Shakespeare corpus
    sentences = trainer.load_shakespeare_corpus()

    if not sentences:
        print("❌ No sentences loaded - exiting")
        return

    # Create Brian2 network
    print("\n" + "=" * 80)
    print("🧠 Creating Brian2 HRR Network...")
    print("=" * 80)

    network = HRRNetwork()

    print("✅ Network created successfully!")

    # Train the network
    training_stats = trainer.train_network(network, args.output)

    print("\n" + "=" * 80)
    print("✅ Training session complete!")
    print(f"💾 Trained network saved to: {args.output}")
    print("=" * 80)
    print("\n📝 To use the trained network:")
    print("   1. Start the main Brian2 GUI: python3 main_brian2.py")
    print("   2. Click 'Load Weights' button")
    print(f"   3. Select: {args.output}")
    print("=" * 80)


if __name__ == "__main__":
    main()
