"""
NEST-style Control Panel adapted for Brian2 HRR Network
Direct port of working NEST control approach
"""

import matplotlib.pyplot as plt
from matplotlib.widgets import Button, TextBox, Slider, CheckButtons
import numpy as np
import os
import glob
import time


class MatplotlibFileDialog:
    """Custom file dialog using matplotlib widgets"""

    def __init__(self, title="File Dialog", dialog_type="save", directory=".", file_extension=".pkl"):
        self.title = title
        self.dialog_type = dialog_type  # "save" or "load"
        self.directory = directory
        self.file_extension = file_extension
        self.selected_file = None
        self.custom_filename = ""
        self.dialog_open = False

    def show_dialog(self):
        """Show the file dialog and return selected filename"""
        self.dialog_open = True
        self.selected_file = None  # CRITICAL: Reset selection at start of each dialog

        # Create dialog window
        self.fig, self.ax = plt.subplots(figsize=(8, 6))
        self.fig.suptitle(self.title, fontsize=14, fontweight='bold')

        # Get available files
        if self.dialog_type == "load":
            pattern = os.path.join(self.directory, f"*{self.file_extension}")
            files = glob.glob(pattern)
            self.file_list = [os.path.basename(f) for f in files]
            self.file_list.sort(reverse=True)  # Most recent first
        else:
            # For save dialog, also get existing files to show as reference
            pattern = os.path.join(self.directory, f"*{self.file_extension}")
            files = glob.glob(pattern)
            self.file_list = [os.path.basename(f) for f in files]
            self.file_list.sort(reverse=True)

        # Setup dialog layout
        self._setup_dialog_layout()

        # Show dialog with timeout to prevent hanging
        plt.show(block=False)

        # Wait for user selection with timeout
        timeout = 30  # 30 second timeout
        start_time = time.time()

        while self.selected_file is None and (time.time() - start_time) < timeout:
            plt.pause(0.1)  # Process events
            if not plt.fignum_exists(self.fig.number):
                break  # Dialog was closed

        # Close figure if still open (now safe because we're outside the event loop)
        # But only if it wasn't already closed (e.g., by Cancel button)
        if plt.fignum_exists(self.fig.number):
            plt.close(self.fig)

        if self.selected_file is None and (time.time() - start_time) >= timeout:
            print("⚠️  Dialog timed out after 30 seconds")

        # Return None if cancelled (empty string means cancel)
        if self.selected_file == "" or self.selected_file is None:
            return None

        return self.selected_file

    def _setup_dialog_layout(self):
        """Setup the dialog layout with buttons and text fields"""
        self.ax.clear()
        self.ax.set_xlim(0, 10)
        self.ax.set_ylim(0, 10)
        self.ax.axis('off')

        current_y = 9

        # Directory info
        abs_dir = os.path.abspath(self.directory)
        self.ax.text(0.5, current_y, f"Directory: {abs_dir}",
                    transform=self.ax.transAxes, ha='left', fontsize=10)
        current_y -= 0.8

        if self.dialog_type == "save":
            # Save dialog
            self.ax.text(0.05, current_y, "Enter filename:",
                        transform=self.ax.transAxes, fontsize=12, fontweight='bold')
            current_y -= 1.0

            # Text input for filename
            ax_text = plt.axes([0.1, current_y/10, 0.6, 0.8/10])
            self.text_input = TextBox(ax_text, '', initial=self.custom_filename)
            self.text_input.on_submit(self._on_text_submit)
            current_y -= 1.5

            # Show recent files for reference
            if self.file_list:
                self.ax.text(0.05, current_y, "Recent files (click to use as template):",
                            transform=self.ax.transAxes, fontsize=10)
                current_y -= 0.6

                for i, filename in enumerate(self.file_list[:5]):  # Show last 5
                    button_y = (current_y - i * 0.6) / 10
                    ax_btn = plt.axes([0.1, button_y, 0.6, 0.4/10])
                    btn = Button(ax_btn, filename)
                    btn.on_clicked(lambda event, name=filename: self._on_file_template_click(name))
                    current_y -= 0.6

        else:
            # Load dialog
            if not self.file_list:
                self.ax.text(0.5, 0.5, "No saved weight files found!",
                            transform=self.ax.transAxes, ha='center', fontsize=12, color='red')
            else:
                self.ax.text(0.05, current_y, "Click a filename to load:",
                            transform=self.ax.transAxes, fontsize=12, fontweight='bold')
                current_y -= 1.0

                # Store button references to keep them alive
                self.file_buttons = []
                for i, filename in enumerate(self.file_list):
                    if current_y < 1.5:  # Don't go too low
                        break
                    button_y = (current_y - i * 0.8) / 10
                    ax_btn = plt.axes([0.1, button_y, 0.7, 0.6/10])
                    btn = Button(ax_btn, filename)
                    btn.on_clicked(lambda event, name=filename: self._on_file_select(name))
                    self.file_buttons.append(btn)  # CRITICAL: Keep reference alive
                    current_y -= 0.8

        # Control buttons
        ax_save = plt.axes([0.1, 0.05, 0.15, 0.08])
        ax_cancel = plt.axes([0.3, 0.05, 0.15, 0.08])

        if self.dialog_type == "save":
            self.save_btn = Button(ax_save, 'Save')
            self.save_btn.on_clicked(self._on_save_click)
        else:
            self.save_btn = Button(ax_save, 'Load')
            self.save_btn.on_clicked(self._on_load_click)

        self.cancel_btn = Button(ax_cancel, 'Cancel')
        self.cancel_btn.on_clicked(self._on_cancel_click)

        plt.tight_layout()

    def _on_text_submit(self, text):
        """Handle text input submission"""
        self.custom_filename = text.strip()

    def _on_file_template_click(self, filename):
        """Use existing filename as template"""
        # Remove extension and timestamp, keep descriptive part
        base_name = filename.replace(self.file_extension, '')
        # Try to extract descriptive part (before timestamp)
        parts = base_name.split('_')
        if len(parts) > 2:
            template = '_'.join(parts[:-1])  # Remove timestamp
        else:
            template = base_name
        self.text_input.set_val(template)

    def _on_file_select(self, filename):
        """Handle file selection for loading"""
        print(f"   🔍 File button clicked: {filename}")
        self.selected_file = filename
        # Don't close here - let the event loop exit naturally

    def _on_save_click(self, event):
        """Handle save button click"""
        filename = self.text_input.text.strip()
        if not filename:
            # Generate auto filename if empty
            timestamp = int(time.time())
            filename = f"network_weights_{timestamp}"

        # Ensure proper extension
        if not filename.endswith(self.file_extension):
            filename += self.file_extension

        self.selected_file = filename
        # Don't close here - let the event loop exit naturally

    def _on_load_click(self, event):
        """Handle load button click (for when no file selected yet)"""
        if self.file_list:
            # Load most recent if no selection made
            self.selected_file = self.file_list[0]
            # Don't close here - let the event loop exit naturally

    def _on_cancel_click(self, event):
        """Handle cancel button click"""
        # Set to empty string to signal cancellation and exit loop
        self.selected_file = ""
        # Close the figure immediately to prevent it being closed twice
        if plt.fignum_exists(self.fig.number):
            plt.close(self.fig)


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
        self.batch_trials = 1  # Number of trials to run (1 = single trial)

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

        # Set reference to this control panel in GUI (for trial counter access)
        self.gui.set_control_panel_ref(self)

        print("✅ NEST-style control panel created")

    def _create_control_window(self):
        """Create separate figure for controls (NEST-style)"""
        self.control_fig = plt.figure(figsize=(4, 8))
        self.control_fig.canvas.manager.set_window_title('Brian2 Vogels Inhibitory STDP Network')

        # Main control area
        self.control_ax = self.control_fig.add_subplot(111)
        self.control_ax.set_xlim(0, 1)
        self.control_ax.set_ylim(0, 1)
        self.control_ax.axis('off')

        # Title (no trial counter - that's on the main raster panel)
        self.title_text = self.control_ax.text(0.5, 0.98, 'Brian2 Vogels Inhibitory STDP Network',
                            ha='center', va='top', fontsize=10, fontweight='bold',
                            transform=self.control_ax.transAxes)

        # Track total trials completed
        self.total_trials_completed = 0

    def _setup_simulation_controls(self):
        """Setup simulation control buttons and inputs (NEST-style)"""

        # Word input textbox
        #ax_word = plt.axes([0.1, 0.95, 0.8, 0.04], figure=self.control_fig)
        ax_word = plt.axes([0.15, 0.95, 0.8, 0.04], figure=self.control_fig)
        #self.textboxes['word'] = TextBox(ax_word, 'Word: ', initial=self.current_word)
        self.textboxes['word'] = TextBox(ax_word, 'Seq: ', initial=self.current_word)
        self.textboxes['word'].on_submit(self._on_word_changed)

        # Run Trial button
        #ax_run = plt.axes([0.1, 0.82, 0.35, 0.04], figure=self.control_fig)
        ax_run = plt.axes([0.1, 0.90, 0.35, 0.04], figure=self.control_fig)
        self.buttons['run_trial'] = Button(ax_run, 'Run Trial', color='lightgreen')
        self.buttons['run_trial'].on_clicked(self._on_run_trial)

        # Batch Trials textbox (replaces Reset Network button)
        #ax_batch = plt.axes([0.55, 0.82, 0.35, 0.04], figure=self.control_fig)
        ax_batch = plt.axes([0.55, 0.90, 0.35, 0.04], figure=self.control_fig)
        self.textboxes['batch_trials'] = TextBox(ax_batch, 'Batch: ', initial='1')
        self.textboxes['batch_trials'].on_submit(self._on_batch_trials_changed)

        # Status display
        #ax_status = plt.axes([0.1, 0.76, 0.8, 0.04], figure=self.control_fig)
        ax_status = plt.axes([0.1, 0.85, 0.8, 0.04], figure=self.control_fig)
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
        self.control_ax.text(0.5, 0.94, 'Network Parameters',
                            ha='center', va='center', fontsize=11, fontweight='bold',
                            transform=self.control_ax.transAxes)

        #y_positions = [0.64, 0.58, 0.52, 0.46, 0.40]  # NEST-style spacing
        y_positions = [0.80, 0.76, 0.72, 0.68, 0.64]  # NEST-style spacing

        # Get current network values for accurate slider initialization
        current_values = self._get_current_network_values()

        # Lateral Inhibition slider (pA units)
        #ax_lat_inh = plt.axes([0.1, y_positions[0], 0.8, 0.03], figure=self.control_fig)
        ax_lat_inh = plt.axes([0.3, y_positions[0], 0.6, 0.03], figure=self.control_fig)
        self.sliders['lateral_inhibition'] = Slider(
            ax_lat_inh, 'Lat. Inhib. (pA)', 0.1, 10.0,
            valinit=current_values['lateral_inhibition'], valfmt='%.1f'
        )
        self.sliders['lateral_inhibition'].on_changed(self._on_lateral_inhibition_changed)

        # Backward Weight slider (pA units)
        #ax_back_w = plt.axes([0.1, y_positions[1], 0.8, 0.03], figure=self.control_fig)
        ax_back_w = plt.axes([0.3, y_positions[1], 0.6, 0.03], figure=self.control_fig)
        self.sliders['backward_weight'] = Slider(
            ax_back_w, 'E→I Weight (pA)', 1.0, 500.0,
            valinit=current_values['backward_weight'], valfmt='%.0f'
        )
        self.sliders['backward_weight'].on_changed(self._on_backward_weight_changed)

        # Input Current slider (pA units)
        #ax_input_i = plt.axes([0.1, y_positions[2], 0.8, 0.03], figure=self.control_fig)
        ax_input_i = plt.axes([0.3, y_positions[2], 0.6, 0.03], figure=self.control_fig)
        self.sliders['input_current'] = Slider(
            ax_input_i, 'Input Curr. (pA)', 100, 2000,
            valinit=current_values['input_current'], valfmt='%.0f'
        )
        self.sliders['input_current'].on_changed(self._on_input_current_changed)

        # Learning Rate slider
        #ax_learn_rate = plt.axes([0.1, y_positions[3], 0.8, 0.03], figure=self.control_fig)
        ax_learn_rate = plt.axes([0.3, y_positions[3], 0.6, 0.03], figure=self.control_fig)
        self.sliders['learning_rate'] = Slider(
            ax_learn_rate, 'Learn Rate', 0.001, 0.1,
            valinit=current_values['learning_rate'], valfmt='%.3f'
        )
        self.sliders['learning_rate'].on_changed(self._on_learning_rate_changed)

        # Background Poisson Rate slider (Hz units)
        #ax_bg_rate = plt.axes([0.1, y_positions[4], 0.8, 0.03], figure=self.control_fig)
        ax_bg_rate = plt.axes([0.3, y_positions[4], 0.6, 0.03], figure=self.control_fig)
        self.sliders['background_rate'] = Slider(
            ax_bg_rate, 'Background (Hz)', 0.0, 500.0,
            valinit=current_values['background_rate'], valfmt='%.1f'
        )
        self.sliders['background_rate'].on_changed(self._on_background_rate_changed)

        # Synapse Display Controls
        self._setup_synapse_controls()

        print("✅ Parameter controls setup with current network values")

    def _setup_synapse_controls(self):
        """Setup synapse display controls"""
        # Synapse display title
        #self.control_ax.text(0.5, 0.38, 'Synapse Display',
        self.control_ax.text(0.5, 0.62, 'Synapse Display',
                            ha='center', va='center', fontsize=11, fontweight='bold',
                            transform=self.control_ax.transAxes)

        # Show synapses checkbox
        #ax_synapse_check = plt.axes([0.1, 0.32, 0.8, 0.04], figure=self.control_fig)
        ax_synapse_check = plt.axes([0.1, 0.52, 0.8, 0.04], figure=self.control_fig)
        from matplotlib.widgets import CheckButtons
        self.synapse_checkbox = CheckButtons(ax_synapse_check, ['Show Synapses'], [False])
        self.synapse_checkbox.on_clicked(self._on_synapse_display_toggle)

        # Synapse weight threshold slider
        #ax_synapse_thresh = plt.axes([0.1, 0.26, 0.8, 0.03], figure=self.control_fig)
        ax_synapse_thresh = plt.axes([0.4, 0.48, 0.5, 0.03], figure=self.control_fig)
        self.sliders['synapse_threshold'] = Slider(
            ax_synapse_thresh, 'Weight Thresh (pA)', 0.01, 100.0,
            valinit=1.0, valfmt='%.1f'
        )
        self.sliders['synapse_threshold'].on_changed(self._on_synapse_threshold_changed)

        # Time window size slider
        #ax_time_window = plt.axes([0.1, 0.23, 0.8, 0.03], figure=self.control_fig)
        ax_time_window = plt.axes([0.4, 0.44, 0.5, 0.03], figure=self.control_fig)
        self.sliders['time_window_size'] = Slider(
            ax_time_window, 'Time Window (ms)', 50.0, 2000.0,
            valinit=300.0, valfmt='%.0f'
        )
        self.sliders['time_window_size'].on_changed(self._on_time_window_size_changed)

        # Auto-follow latest spikes checkbox
        #ax_auto_follow = plt.axes([0.1, 0.20, 0.8, 0.04], figure=self.control_fig)
        ax_auto_follow = plt.axes([0.1, 0.40, 0.8, 0.04], figure=self.control_fig)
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
        self.time_window_size = 300.0  # ms

        print("✅ Synapse display controls setup")

    def _setup_inhibitory_holes_controls(self):
        """Setup inhibitory holes display controls"""
        # Show inhibitory holes checkbox
        #ax_inhib_holes_check = plt.axes([0.1, 0.14, 0.8, 0.04], figure=self.control_fig)
        ax_inhib_holes_check = plt.axes([0.1, 0.37, 0.8, 0.04], figure=self.control_fig)
        self.inhibitory_holes_checkbox = CheckButtons(ax_inhib_holes_check, ['Show Inhibitory Holes'], [False])
        self.inhibitory_holes_checkbox.on_clicked(self._on_inhibitory_holes_display_toggle)

        # Inhibitory holes threshold slider
        #ax_inhib_holes_thresh = plt.axes([0.1, 0.08, 0.8, 0.03], figure=self.control_fig)
        ax_inhib_holes_thresh = plt.axes([0.3, 0.34, 0.6, 0.03], figure=self.control_fig)
        self.sliders['inhibitory_hole_threshold'] = Slider(
            ax_inhib_holes_thresh, 'Inhib Hole Thresh', 0.0, 0.15,
            valinit=0.003, valfmt='%.4f'
        )
        self.sliders['inhibitory_hole_threshold'].on_changed(self._on_inhibitory_hole_threshold_changed)

        print("✅ Inhibitory holes display controls setup")

    def _setup_analysis_controls(self):
        """Setup letter pair analysis controls"""
        # Letter Pair Analysis button
        #ax_analysis = plt.axes([0.1, 0.02, 0.8, 0.04], figure=self.control_fig)
        ax_analysis = plt.axes([0.1, 0.30, 0.8, 0.04], figure=self.control_fig)
        self.buttons['analysis'] = Button(ax_analysis, 'Letter Pair Analysis', color='lightblue')
        self.buttons['analysis'].on_clicked(self._on_show_analysis_panel)

        # Save/Load Weights buttons
        ax_save_weights = plt.axes([0.1, 0.26, 0.38, 0.03], figure=self.control_fig)
        self.buttons['save_weights'] = Button(ax_save_weights, 'Save Weights')
        self.buttons['save_weights'].on_clicked(self._on_save_weights)

        ax_load_weights = plt.axes([0.52, 0.26, 0.38, 0.03], figure=self.control_fig)
        self.buttons['load_weights'] = Button(ax_load_weights, 'Load Weights')
        self.buttons['load_weights'].on_clicked(self._on_load_weights)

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

    def _on_batch_trials_changed(self, text):
        """Handle batch trials input change"""
        try:
            batch_count = int(text.strip())
            if batch_count < 1:
                batch_count = 1
            self.batch_trials = batch_count
            self._update_status(f"Batch trials set to: {batch_count}")
            print(f"🔢 Batch trials set to: {batch_count}")
        except ValueError:
            print(f"⚠️  Invalid batch trials value: '{text}', keeping current value: {self.batch_trials}")
            self._update_status(f"Invalid batch value, using: {self.batch_trials}")

    def _on_run_trial(self, event):
        """Handle run trial button click - supports batch mode"""
        if self.batch_trials > 1:
            print(f"🚀 Running {self.batch_trials} trials for word: '{self.current_word}'")
        else:
            print(f"🚀 Running trial for word: '{self.current_word}'")

        self._update_status(f"Running {self.batch_trials} trial(s): '{self.current_word}'...")

        try:
            # Make sure data adapter has current network reference
            self.data_adapter.network = self.network

            # Run trials in batch
            for trial_num in range(self.batch_trials):
                if self.batch_trials > 1:
                    print(f"\n{'='*60}")
                    print(f"🔧 Trial {trial_num + 1}/{self.batch_trials}")
                    print(f"{'='*60}")
                    self._update_status(f"Trial {trial_num + 1}/{self.batch_trials}: '{self.current_word}'...")

                # Run Brian2 simulation
                print(f"🔧 Running simulation for '{self.current_word}'...")
                results = self.network.run_simulation(duration=300, word=self.current_word)
                self.current_results = results

                # Increment trial counter
                self.total_trials_completed += 1

                # Update visualization after EVERY trial (so user can see progress)
                print(f"🔧 Simulation complete, updating visualization...")
                self.gui.update_display(results)
                print(f"🔧 Visualization update complete")

                # Update trial counter in title
                self._update_trial_counter()

                # Force display update to show changes immediately
                self.gui.fig.canvas.draw()
                self.gui.fig.canvas.flush_events()
                plt.pause(0.01)  # Brief pause to allow GUI to update

                # Update status for each trial
                total_spikes = len(results['repr_spikes'].t) + len(results['inhib_spikes'].t)
                print(f"✅ Trial {trial_num + 1} complete: {len(results['repr_spikes'].t)} repr spikes, {len(results['inhib_spikes'].t)} inhib spikes")

            # Final status update
            if self.batch_trials > 1:
                total_spikes = len(results['repr_spikes'].t) + len(results['inhib_spikes'].t)
                self._update_status(f"Batch complete: {self.batch_trials} trials, {total_spikes} spikes (last trial)")
                print(f"\n{'='*60}")
                print(f"✅ Batch training complete: {self.batch_trials} trials")
                print(f"{'='*60}\n")
            else:
                total_spikes = len(results['repr_spikes'].t) + len(results['inhib_spikes'].t)
                self._update_status(f"Trial complete: {total_spikes} total spikes")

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

            # Reset trial counter
            self.total_trials_completed = 0
            self._update_trial_counter()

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
            self.gui._update_raster_view()
            print("🔧 Refreshed raster view with synapses")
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
            self.gui._update_raster_view()
            print("🔧 Refreshed raster view with updated threshold")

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
            self.gui._update_raster_view()
            print("🔧 Refreshed raster view with inhibitory holes")

    def _on_inhibitory_hole_threshold_changed(self, val):
        """Handle inhibitory hole threshold slider change"""
        self.inhibitory_hole_threshold = val
        print(f"\n🔧 ===== INHIBITORY HOLE THRESHOLD CHANGED ===== ")
        print(f"🔧 New threshold: {val:.4f}")
        self._update_status(f"Inhib thresh: {val:.4f}")

        # Update GUI threshold
        self.gui.inhibitory_hole_threshold = val

        # Refresh display if inhibitory holes are shown
        if self.show_inhibitory_holes and hasattr(self.gui, 'current_spike_data') and self.gui.current_spike_data:
            print(f"🔧 Inhibitory holes are enabled - refreshing display...")
            # Convert current spike data to the format expected by _update_raster_plot
            nest_data = {
                'spike_times': self.gui.current_spike_data['spike_times'],
                'neuron_ids': self.gui.current_spike_data['neuron_ids']
            }
            self.gui._update_raster_view()
            print("🔧 Refreshed raster view with updated inhibitory hole threshold")
            print("🔧 ============================================= \n")
        else:
            print(f"🔧 Inhibitory holes disabled or no spike data - skipping refresh")
            print("🔧 ============================================= \n")

    def _on_time_window_size_changed(self, val):
        """Handle time window size slider change"""
        self.time_window_size = val
        print(f"🔧 Time window size: {val:.0f}ms")
        self._update_status(f"Time window: {val:.0f}ms")

        # Update GUI time window size
        self.gui.time_window_size = val

        # Refresh display with new time window
        if hasattr(self.gui, 'current_spike_data') and self.gui.current_spike_data:
            self.gui._update_raster_view()
            print("🔧 Refreshed raster view with new time window size")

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

    def _on_save_weights(self, event):
        """Handle save weights button click"""
        print("💾 Save Weights button clicked...")
        try:
            # Create dialog for filename
            dialog = MatplotlibFileDialog(
                title="Save Weights As...",
                dialog_type="save",
                directory=".",
                file_extension=".pkl"
            )

            selected_filename = dialog.show_dialog()

            if not selected_filename:
                print("❌ Save cancelled by user")
                return

            # Ensure .pkl extension
            if not selected_filename.endswith('.pkl'):
                selected_filename += '.pkl'

            # Save weights
            self.network.save_weights(selected_filename)
            self._update_status(f"Saved: {os.path.basename(selected_filename)}")
            print(f"✅ Weights saved to {selected_filename}")

        except Exception as e:
            error_msg = f"Save failed: {str(e)}"
            self._update_status(error_msg)
            print(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()

    def _on_load_weights(self, event):
        """Handle load weights button click"""
        print("📂 Load Weights button clicked...")
        try:
            # Create dialog for file selection
            dialog = MatplotlibFileDialog(
                title="Load Weights From...",
                dialog_type="load",
                directory=".",
                file_extension=".pkl"
            )

            selected_filename = dialog.show_dialog()

            print(f"   🔍 Dialog returned filename: '{selected_filename}'")

            if not selected_filename:
                print("❌ No file selected")
                return

            # Construct full path if needed (dialog returns basename only)
            if not os.path.isabs(selected_filename):
                full_path = os.path.join(dialog.directory, selected_filename)
                print(f"   🔍 Constructed full path: '{full_path}'")
            else:
                full_path = selected_filename
                print(f"   🔍 Using absolute path: '{full_path}'")

            # Load weights
            print(f"   📂 Loading weights from: {full_path}")
            self.network.load_weights(full_path)
            self._update_status(f"Loaded: {os.path.basename(selected_filename)}")
            print(f"✅ Weights loaded from {selected_filename}")

            # Update weight histograms directly
            if self.gui:
                print("🔄 Updating weight histograms...")
                print(f"   🔍 Available axes: {list(self.gui.axes.keys())}")
                try:
                    # Update excitatory weights - MATCH THE TRIAL DISPLAY EXACTLY
                    ax_exc = self.gui.axes.get('excitatory_weights')
                    print(f"   🔍 Got excitatory axis: {ax_exc}")
                    if ax_exc:
                        ax_exc.clear()
                        exc_weights = self.network.main_forward_synapses.w[:]
                        print(f"   📊 Plotting excitatory weights: min={exc_weights.min():.6f}, max={exc_weights.max():.6f}, mean={exc_weights.mean():.6f}, count={len(exc_weights)}")

                        # Use same style as trial display
                        n, bins, patches = ax_exc.hist(exc_weights, bins=100, alpha=0.7, color='lightgreen', edgecolor='black')
                        ax_exc.set_yscale('log')  # CRITICAL: Use log scale like trial display

                        mean_weight = exc_weights.mean()
                        std_weight = exc_weights.std()
                        min_weight = exc_weights.min()
                        max_weight = exc_weights.max()

                        ax_exc.set_title(f'Excitatory Weights\n(μ={mean_weight:.4f}, σ={std_weight:.4f})')
                        ax_exc.set_xlabel('Weight (nS)')
                        ax_exc.set_ylabel('Count (log scale)')
                        ax_exc.grid(True, alpha=0.3, which='both')
                        print(f"   📊 Excitatory histogram: 100 bins, log scale, range=[{min_weight:.6f}, {max_weight:.6f}]")

                    # Update inhibitory weights - MATCH THE TRIAL DISPLAY EXACTLY
                    ax_inh = self.gui.axes.get('inhibitory_weights')
                    if ax_inh:
                        ax_inh.clear()
                        inh_weights = self.network.lateral_inhibitory_synapses.w[:]
                        print(f"   📊 Plotting inhibitory weights: min={inh_weights.min():.6f}, max={inh_weights.max():.6f}, mean={inh_weights.mean():.6f}, count={len(inh_weights)}")

                        # Use same style as trial display
                        n, bins, patches = ax_inh.hist(inh_weights, bins=100, alpha=0.7, color='skyblue', edgecolor='black')
                        ax_inh.set_yscale('log')  # CRITICAL: Use log scale like trial display

                        mean_weight = inh_weights.mean()
                        std_weight = inh_weights.std()
                        min_weight = inh_weights.min()
                        max_weight = inh_weights.max()

                        ax_inh.set_title(f'Inhibitory Weights\n(μ={mean_weight:.4f}, σ={std_weight:.4f})')
                        ax_inh.set_xlabel('Weight (nS)')
                        ax_inh.set_ylabel('Count (log scale)')
                        ax_inh.grid(True, alpha=0.3, which='both')
                        print(f"   📊 Inhibitory histogram: 100 bins, log scale, range=[{min_weight:.6f}, {max_weight:.6f}]")

                    # Force complete redraw
                    self.gui.fig.canvas.draw()
                    self.gui.fig.canvas.flush_events()
                    print("✅ Weight histograms updated and redrawn")
                except Exception as e:
                    print(f"⚠️  Could not update weight plots: {e}")
                    import traceback
                    traceback.print_exc()

        except Exception as e:
            error_msg = f"Load failed: {str(e)}"
            self._update_status(error_msg)
            print(f"❌ {error_msg}")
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

    def _update_trial_counter(self):
        """Update the trial counter in the main GUI title"""
        # Only update main GUI title, not control panel (to reduce clutter)
        if hasattr(self.gui, 'title_text'):
            self.gui.title_text.set_text(f'Brian2 Vogels Inhibitory STDP Network - Trials: {self.total_trials_completed}')
            self.gui.fig.canvas.draw_idle()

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
