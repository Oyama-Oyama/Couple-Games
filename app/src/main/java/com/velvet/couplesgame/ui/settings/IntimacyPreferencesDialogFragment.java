package com.velvet.couplesgame.ui.settings;

import android.app.Dialog;
import android.content.DialogInterface;
import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.widget.Button;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.appcompat.app.AlertDialog;
import androidx.fragment.app.DialogFragment;

import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.profile.IntimacyPreferenceManager;
import com.velvet.couplesgame.databinding.DialogIntimacyPreferencesBinding;
import com.velvet.couplesgame.databinding.ItemIntimacyPreferenceBinding;
import com.velvet.couplesgame.ui.common.HapticHelper;

import java.util.EnumSet;
import java.util.Set;

/**
 * Editable dialog for the couple's saved play-style preferences.
 *
 * <p>The previous implementation inflated a view in {@code onCreateView} and then built and
 * showed a second {@code AlertDialog} from {@code onViewCreated}. The same root view ended up
 * attached to two dialogs, which crashes as soon as the entry is tapped. This version owns
 * exactly one dialog through {@link #onCreateDialog(Bundle)} - the same pattern used by the
 * reward wallet - and keeps editing / unchecking / clear-all behaviour.
 */
public class IntimacyPreferencesDialogFragment extends DialogFragment {
    public static final String TAG = "intimacy_preferences_dialog";
    public static final String RESULT_KEY = "intimacy_preferences_changed";

    private DialogIntimacyPreferencesBinding binding;
    private AppContainer container;
    private final EnumSet<IntimacyPreferenceManager.Style> working =
            EnumSet.noneOf(IntimacyPreferenceManager.Style.class);

    public static IntimacyPreferencesDialogFragment newInstance() {
        return new IntimacyPreferencesDialogFragment();
    }

    @NonNull
    @Override
    public Dialog onCreateDialog(@Nullable Bundle savedInstanceState) {
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();
        binding = DialogIntimacyPreferencesBinding.inflate(LayoutInflater.from(requireContext()));

        working.clear();
        working.addAll(container.intimacyPreferenceManager.getSelectedStyles());
        renderRows();

        MaterialAlertDialogBuilder builder = new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.intimacy_preferences_title)
                .setView(binding.getRoot())
                .setNegativeButton(R.string.intimacy_preferences_clear_all, null)
                .setPositiveButton(R.string.intimacy_preferences_save,
                        (dialog, which) -> saveAndClose());

        AlertDialog dialog = builder.create();
        // Keep "clear all" from dismissing the dialog: it edits the in-progress selection.
        dialog.setOnShowListener(d -> {
            Button clearButton = dialog.getButton(DialogInterface.BUTTON_NEGATIVE);
            if (clearButton != null) clearButton.setOnClickListener(v -> clearAll());
        });
        return dialog;
    }

    /** Render every style as a toggleable row; unchecking removes it when saved. */
    private void renderRows() {
        if (binding == null) return;
        binding.containerPrefItems.removeAllViews();

        int[] labels = {
                R.string.intimacy_style_romantic,
                R.string.intimacy_style_playful,
                R.string.intimacy_style_sensory,
                R.string.intimacy_style_imaginative
        };
        IntimacyPreferenceManager.Style[] styles = IntimacyPreferenceManager.Style.values();
        for (int i = 0; i < styles.length && i < labels.length; i++) {
            IntimacyPreferenceManager.Style style = styles[i];
            ItemIntimacyPreferenceBinding row = ItemIntimacyPreferenceBinding.inflate(
                    LayoutInflater.from(requireContext()), binding.containerPrefItems, false);
            row.cbPrefStyle.setText(labels[i]);
            row.cbPrefStyle.setChecked(working.contains(style));
            row.cbPrefStyle.setOnCheckedChangeListener((button, checked) -> {
                HapticHelper.tick(button);
                if (checked) working.add(style);
                else working.remove(style);
            });
            binding.containerPrefItems.addView(row.getRoot());
        }

        // The rows stay visible even when nothing is saved: they are how new preferences
        // are added. The empty hint is only additional guidance, never a list replacement.
        binding.tvPrefEmpty.setVisibility(working.isEmpty() ? View.VISIBLE : View.GONE);
        binding.containerPrefItems.setVisibility(View.VISIBLE);
    }

    /**
     * Clearing only resets the four saved style flags in local SharedPreferences. It does
     * not touch boundary rules, the intensity ceiling, vouchers or any other data, so ask
     * for confirmation and say exactly what will be removed.
     */
    private void clearAll() {
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.intimacy_preferences_clear_all)
                .setMessage(R.string.intimacy_preferences_clear_all_confirm)
                .setNegativeButton(android.R.string.cancel, null)
                .setPositiveButton(R.string.intimacy_preferences_clear_all, (d, which) -> {
                    if (container == null) return;
                    if (!container.intimacyPreferenceManager.saveSelectedStyles(
                            java.util.Collections.<IntimacyPreferenceManager.Style>emptySet())) {
                        working.clear();
                        working.addAll(container.intimacyPreferenceManager.getSelectedStyles());
                        renderRows();
                        Toast.makeText(requireContext(), R.string.intimacy_preferences_save_failed,
                                Toast.LENGTH_LONG).show();
                        return;
                    }
                    working.clear();
                    renderRows();
                    Toast.makeText(requireContext(), R.string.intimacy_preferences_saved,
                            Toast.LENGTH_SHORT).show();
                })
                .show();
    }

    private void saveAndClose() {
        if (container == null) return;
        Set<IntimacyPreferenceManager.Style> snapshot = EnumSet.copyOf(working);
        if (!container.intimacyPreferenceManager.saveSelectedStyles(snapshot)) {
            Toast.makeText(requireContext(), R.string.intimacy_preferences_save_failed,
                    Toast.LENGTH_LONG).show();
            return;
        }
        Toast.makeText(requireContext(), R.string.intimacy_preferences_saved,
                Toast.LENGTH_SHORT).show();
        dismiss();
    }

    /** Let the host refresh preference-based recommendations after any edit. */
    private void notifyChanged() {
        if (isAdded()) {
            getParentFragmentManager().setFragmentResult(RESULT_KEY, new Bundle());
        }
    }

    @Override
    public void onDismiss(@NonNull DialogInterface dialog) {
        binding = null;
        notifyChanged();
        super.onDismiss(dialog);
    }
}
