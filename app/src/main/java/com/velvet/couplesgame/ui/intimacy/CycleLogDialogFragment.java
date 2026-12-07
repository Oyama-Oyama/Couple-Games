package com.velvet.couplesgame.ui.intimacy;

import android.app.Dialog;
import android.os.Bundle;
import android.text.TextUtils;
import android.view.LayoutInflater;
import android.view.View;
import android.widget.Toast;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.appcompat.app.AlertDialog;
import androidx.fragment.app.DialogFragment;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.intimacy.CycleLog;
import com.velvet.couplesgame.databinding.DialogCycleLogBinding;
import java.time.LocalDate;
import java.util.LinkedHashSet;
import java.util.Set;

/** Logs flow, mood, symptoms and a note for a single day, locally. */
public class CycleLogDialogFragment extends DialogFragment {
    public static final String TAG = "private_cycle_log_dialog";

    private static final String ARG_DATE = "date";
    private static final String ARG_FLOW = "flow";
    private static final String ARG_MOOD = "mood";
    private static final String ARG_SYMPTOMS = "symptoms";
    private static final String ARG_NOTE = "note";
    private static final String ARG_EXISTING = "existing";

    private DialogCycleLogBinding binding;

    public static CycleLogDialogFragment newInstance(LocalDate date, @Nullable CycleLog existing) {
        CycleLogDialogFragment fragment = new CycleLogDialogFragment();
        Bundle args = new Bundle();
        args.putString(ARG_DATE, date.toString());
        args.putInt(ARG_FLOW, existing == null ? 0 : existing.flow);
        args.putInt(ARG_MOOD, existing == null ? 0 : existing.mood);
        args.putString(ARG_SYMPTOMS, existing == null ? "" : existing.symptoms);
        args.putString(ARG_NOTE, existing == null ? "" : existing.note);
        args.putBoolean(ARG_EXISTING, existing != null);
        fragment.setArguments(args);
        return fragment;
    }

    @NonNull
    @Override
    public Dialog onCreateDialog(@Nullable Bundle savedInstanceState) {
        binding = DialogCycleLogBinding.inflate(LayoutInflater.from(requireContext()));
        binding.btnMood1.setText(IntimacyUi.moodEmoji(1));
        binding.btnMood2.setText(IntimacyUi.moodEmoji(2));
        binding.btnMood3.setText(IntimacyUi.moodEmoji(3));
        binding.btnMood4.setText(IntimacyUi.moodEmoji(4));
        binding.btnMood5.setText(IntimacyUi.moodEmoji(5));
        Bundle args = requireArguments();
        LocalDate date = LocalDate.parse(args.getString(ARG_DATE, LocalDate.now().toString()));
        binding.tvLogDate.setText(IntimacyUi.formatDate(requireContext(), date));

        binding.toggleFlow.check(flowButtonId(args.getInt(ARG_FLOW, 0)));
        int mood = args.getInt(ARG_MOOD, 0);
        if (mood >= 1 && mood <= 5) binding.toggleMood.check(moodButtonId(mood));
        Set<String> symptoms = splitKeys(args.getString(ARG_SYMPTOMS, ""));
        binding.chipCramps.setChecked(symptoms.contains("cramps"));
        binding.chipHeadache.setChecked(symptoms.contains("headache"));
        binding.chipFatigue.setChecked(symptoms.contains("fatigue"));
        binding.chipCravings.setChecked(symptoms.contains("cravings"));
        binding.chipBloating.setChecked(symptoms.contains("bloating"));
        binding.chipBackache.setChecked(symptoms.contains("backache"));
        binding.editNote.setText(args.getString(ARG_NOTE, ""));

        AlertDialog dialog = new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.cycle_title)
                .setView(binding.getRoot())
                .setNegativeButton(R.string.cycle_cancel, null)
                .setPositiveButton(R.string.cycle_save, null)
                .setNeutralButton(R.string.cycle_delete, null)
                .create();

        dialog.setOnShowListener(ignored -> {
            boolean futureDate = date.isAfter(LocalDate.now());
            if (!args.getBoolean(ARG_EXISTING, false)) {
                dialog.getButton(AlertDialog.BUTTON_NEUTRAL).setVisibility(
                        View.GONE);
            }
            if (futureDate) {
                dialog.getButton(AlertDialog.BUTTON_POSITIVE).setVisibility(View.GONE);
            }
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v ->
                    save(dialog));
            dialog.getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener(v ->
                    delete(dialog));
        });
        return dialog;
    }

    private void save(AlertDialog dialog) {
        LocalDate date = LocalDate.parse(requireArguments().getString(
                ARG_DATE, LocalDate.now().toString()));
        if (date.isAfter(LocalDate.now())) {
            Toast.makeText(requireContext(), R.string.cycle_future_log_disabled,
                    Toast.LENGTH_SHORT).show();
            return;
        }
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(false);
        AppContainer container = ((CouplesGameApp) requireActivity().getApplication())
                .getContainer();
        String dateIso = requireArguments().getString(ARG_DATE, LocalDate.now().toString());
        CycleLog log = new CycleLog(
                dateIso,
                selectedFlow(),
                selectedMood(),
                CycleLog.joinSymptoms(selectedSymptoms()),
                text(binding.editNote.getText()),
                System.currentTimeMillis());
        Runnable done = () -> {
            setChangedResult();
            if (isAdded()) dialog.dismiss();
        };
        if (log.isEmpty()) {
            container.intimacyRepository.deleteCycleLog(dateIso, done);
        } else {
            container.intimacyRepository.saveCycleLog(log, done);
        }
    }

    private void delete(AlertDialog dialog) {
        dialog.getButton(AlertDialog.BUTTON_NEUTRAL).setEnabled(false);
        AppContainer container = ((CouplesGameApp) requireActivity().getApplication())
                .getContainer();
        String dateIso = requireArguments().getString(ARG_DATE, LocalDate.now().toString());
        container.intimacyRepository.deleteCycleLog(dateIso, () -> {
            if (isAdded()) {
                Toast.makeText(requireContext(), R.string.cycle_deleted, Toast.LENGTH_SHORT).show();
            }
            setChangedResult();
            if (isAdded()) dialog.dismiss();
        });
    }

    private void setChangedResult() {
        if (isAdded()) {
            getParentFragmentManager().setFragmentResult(
                    CycleCalendarFragment.RESULT_CHANGED, new Bundle());
        }
    }

    private int selectedFlow() {
        int checked = binding.toggleFlow.getCheckedButtonId();
        if (checked == R.id.btn_flow_light) return CycleLog.FLOW_LIGHT;
        if (checked == R.id.btn_flow_medium) return CycleLog.FLOW_MEDIUM;
        if (checked == R.id.btn_flow_heavy) return CycleLog.FLOW_HEAVY;
        return CycleLog.FLOW_NONE;
    }

    private int selectedMood() {
        int checked = binding.toggleMood.getCheckedButtonId();
        if (checked == R.id.btn_mood_1) return 1;
        if (checked == R.id.btn_mood_2) return 2;
        if (checked == R.id.btn_mood_3) return 3;
        if (checked == R.id.btn_mood_4) return 4;
        if (checked == R.id.btn_mood_5) return 5;
        return CycleLog.MOOD_UNSET;
    }

    private Set<String> selectedSymptoms() {
        Set<String> keys = new LinkedHashSet<>();
        if (binding.chipCramps.isChecked()) keys.add("cramps");
        if (binding.chipHeadache.isChecked()) keys.add("headache");
        if (binding.chipFatigue.isChecked()) keys.add("fatigue");
        if (binding.chipCravings.isChecked()) keys.add("cravings");
        if (binding.chipBloating.isChecked()) keys.add("bloating");
        if (binding.chipBackache.isChecked()) keys.add("backache");
        return keys;
    }

    private static Set<String> splitKeys(String raw) {
        Set<String> keys = new LinkedHashSet<>();
        if (TextUtils.isEmpty(raw)) return keys;
        for (String part : raw.split(",")) {
            if (!part.trim().isEmpty()) keys.add(part.trim());
        }
        return keys;
    }

    private static int flowButtonId(int flow) {
        switch (flow) {
            case CycleLog.FLOW_LIGHT: return R.id.btn_flow_light;
            case CycleLog.FLOW_MEDIUM: return R.id.btn_flow_medium;
            case CycleLog.FLOW_HEAVY: return R.id.btn_flow_heavy;
            default: return R.id.btn_flow_none;
        }
    }

    private static int moodButtonId(int mood) {
        switch (mood) {
            case 1: return R.id.btn_mood_1;
            case 2: return R.id.btn_mood_2;
            case 3: return R.id.btn_mood_3;
            case 4: return R.id.btn_mood_4;
            default: return R.id.btn_mood_5;
        }
    }

    private static String text(CharSequence value) {
        return value == null ? "" : value.toString().trim();
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        binding = null;
    }
}
