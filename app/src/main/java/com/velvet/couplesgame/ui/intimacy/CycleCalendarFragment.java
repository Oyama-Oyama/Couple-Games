package com.velvet.couplesgame.ui.intimacy;

import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.Gravity;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.intimacy.CycleLog;
import com.velvet.couplesgame.core.intimacy.CyclePredictor;
import com.velvet.couplesgame.core.intimacy.MoodTrendAnalyzer;
import com.velvet.couplesgame.databinding.DialogCycleSettingsBinding;
import com.velvet.couplesgame.databinding.FragmentCycleCalendarBinding;
import com.velvet.couplesgame.ui.common.HapticHelper;
import java.time.DayOfWeek;
import java.time.LocalDate;
import java.time.YearMonth;
import java.time.format.TextStyle;
import java.time.temporal.WeekFields;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Month calendar with local period / ovulation predictions and mood logging. */
public class CycleCalendarFragment extends Fragment {
    public static final String RESULT_CHANGED = "private_cycle_log_changed";

    private static final int CELL_HEIGHT_DP = 38;

    private FragmentCycleCalendarBinding binding;
    private AppContainer container;
    private YearMonth visibleMonth = YearMonth.now();
    private List<CycleLog> logs = new ArrayList<>();
    private CyclePredictor predictor;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup parent,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentCycleCalendarBinding.inflate(inflater, parent, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();

        binding.btnMonthPrev.setOnClickListener(v -> {
            HapticHelper.tick(v);
            visibleMonth = visibleMonth.minusMonths(1);
            render();
        });
        binding.btnMonthNext.setOnClickListener(v -> {
            HapticHelper.tick(v);
            visibleMonth = visibleMonth.plusMonths(1);
            render();
        });
        binding.btnLogToday.setOnClickListener(v -> {
            HapticHelper.tick(v);
            openLog(LocalDate.now());
        });
        binding.btnCycleSettings.setOnClickListener(v -> {
            HapticHelper.tick(v);
            showSettings();
        });

        binding.legendPeriod.setText("● " + getString(R.string.cycle_legend_period));
        binding.legendPredicted.setText("● " + getString(R.string.cycle_legend_predicted));
        binding.legendOvulation.setText("● " + getString(R.string.cycle_legend_ovulation));
        binding.legendFertile.setText("● " + getString(R.string.cycle_legend_fertile));

        getChildFragmentManager().setFragmentResultListener(
                RESULT_CHANGED, getViewLifecycleOwner(), (key, result) -> loadLogs());
        loadLogs();
    }

    private void loadLogs() {
        if (container == null) return;
        container.intimacyRepository.loadCycleLogs(result -> {
            if (binding == null || !isAdded()) return;
            logs = result == null ? new ArrayList<>() : result;
            predictor = container.intimacyRepository.buildPredictor(logs);
            render();
        });
    }

    private void render() {
        if (binding == null) return;
        binding.tvMonthLabel.setText(IntimacyUi.formatMonth(requireContext(), visibleMonth));
        renderSummary();
        renderWeekdays();
        renderGrid();
    }

    private void renderSummary() {
        if (predictor == null || !predictor.hasData()) {
            binding.tvNextPeriod.setText(R.string.cycle_no_data);
            binding.tvOvulation.setVisibility(View.GONE);
            binding.tvFertile.setVisibility(View.GONE);
            binding.tvMoodForecast.setVisibility(View.GONE);
            return;
        }
        LocalDate today = LocalDate.now();
        LocalDate next = predictor.nextPeriodOnOrAfter(today);
        int days = predictor.daysUntilNextPeriod(today);
        String nextDate = IntimacyUi.formatDate(requireContext(), next);
        if (days < 0) {
            binding.tvNextPeriod.setText(getString(R.string.cycle_next_period_late,
                    -days, nextDate));
        } else if (days == 0) {
            binding.tvNextPeriod.setText(getString(R.string.cycle_next_period_today, nextDate));
        } else {
            binding.tvNextPeriod.setText(getString(R.string.cycle_next_period_fmt, days, nextDate));
        }

        LocalDate ovulation = predictor.ovulationFor(next);
        binding.tvOvulation.setText(getString(R.string.cycle_ovulation_fmt,
                IntimacyUi.formatDate(requireContext(), ovulation)));
        binding.tvOvulation.setVisibility(View.VISIBLE);

        binding.tvFertile.setText(getString(R.string.cycle_fertile_fmt,
                IntimacyUi.formatDate(requireContext(), predictor.fertileStart(next)),
                IntimacyUi.formatDate(requireContext(), predictor.fertileEnd(next))));
        binding.tvFertile.setVisibility(View.VISIBLE);

        int mood = MoodTrendAnalyzer.predictMood(predictor, logs, today);
        String moodValue = IntimacyUi.moodEmoji(mood);
        if (moodValue.isEmpty()) {
            int moodRes = IntimacyUi.moodLabelRes(mood);
            if (moodRes != 0) moodValue = getString(moodRes);
        }
        if (!moodValue.isEmpty()) {
            binding.tvMoodForecast.setText(getString(R.string.cycle_mood_fmt, moodValue));
            binding.tvMoodForecast.setVisibility(View.VISIBLE);
        } else {
            binding.tvMoodForecast.setVisibility(View.GONE);
        }
    }

    private void renderWeekdays() {
        LinearLayout row = binding.weekdayRow;
        row.removeAllViews();
        Locale locale = requireContext().getResources().getConfiguration().getLocales().get(0);
        DayOfWeek first = WeekFields.of(locale).getFirstDayOfWeek();
        for (int i = 0; i < 7; i++) {
            TextView cell = new TextView(requireContext());
            cell.setLayoutParams(new LinearLayout.LayoutParams(0,
                    ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
            cell.setGravity(Gravity.CENTER);
            cell.setTextSize(10f);
            cell.setTextColor(IntimacyUi.themeColor(requireContext(),
                    R.attr.velvetTextMuted, 0xFF888888));
            cell.setText(first.plus(i).getDisplayName(TextStyle.SHORT, locale));
            row.addView(cell);
        }
    }

    private void renderGrid() {
        LinearLayout grid = binding.calendarGrid;
        grid.removeAllViews();

        Locale locale = requireContext().getResources().getConfiguration().getLocales().get(0);
        DayOfWeek firstDay = WeekFields.of(locale).getFirstDayOfWeek();
        LocalDate firstOfMonth = visibleMonth.atDay(1);
        int offset = (firstOfMonth.getDayOfWeek().getValue() - firstDay.getValue() + 7) % 7;
        int daysInMonth = visibleMonth.lengthOfMonth();
        LocalDate today = LocalDate.now();

        int position = 0;
        for (int week = 0; week < 6; week++) {
            LinearLayout row = new LinearLayout(requireContext());
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setLayoutParams(new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            for (int column = 0; column < 7; column++) {
                int day = position - offset + 1;
                position++;
                if (day < 1 || day > daysInMonth) {
                    row.addView(emptyCell());
                    continue;
                }
                LocalDate date = visibleMonth.atDay(day);
                row.addView(dayCell(date, today));
            }
            grid.addView(row);
        }
    }

    private View emptyCell() {
        View view = new View(requireContext());
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                0, dp(CELL_HEIGHT_DP), 1f);
        params.setMargins(dp(2), dp(2), dp(2), dp(2));
        view.setLayoutParams(params);
        return view;
    }

    private TextView dayCell(LocalDate date, LocalDate today) {
        TextView cell = new TextView(requireContext());
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                0, dp(CELL_HEIGHT_DP), 1f);
        params.setMargins(dp(2), dp(2), dp(2), dp(2));
        cell.setLayoutParams(params);
        cell.setGravity(Gravity.CENTER);
        cell.setTextSize(13f);
        cell.setText(String.valueOf(date.getDayOfMonth()));

        CyclePredictor.DayKind kind = predictor == null
                ? CyclePredictor.DayKind.NORMAL
                : predictor.kindFor(date);
        int textColor = IntimacyUi.themeColor(requireContext(), R.attr.velvetTextPrimary,
                0xFF222222);
        GradientDrawable background = new GradientDrawable();
        background.setShape(GradientDrawable.RECTANGLE);
        background.setCornerRadius(dp(CELL_HEIGHT_DP) / 2f);

        switch (kind) {
            case PERIOD:
                background.setColor(IntimacyUi.PERIOD_COLOR);
                textColor = 0xFFFFFFFF;
                break;
            case PREDICTED_PERIOD:
                background.setColor(0x22E91E63);
                background.setStroke(dp(1), IntimacyUi.PREDICTED_COLOR);
                textColor = IntimacyUi.PERIOD_COLOR;
                break;
            case OVULATION:
                background.setColor(IntimacyUi.OVULATION_COLOR);
                textColor = 0xFFFFFFFF;
                break;
            case FERTILE:
                background.setColor(0x33B39DDB);
                break;
            default:
                background.setColor(0x00000000);
                break;
        }
        if (date.equals(today)) {
            background.setStroke(dp(2), IntimacyUi.themeColor(requireContext(),
                    R.attr.velvetAccent, 0xFF7A3B5E));
            cell.setTypeface(cell.getTypeface(), android.graphics.Typeface.BOLD);
        }
        cell.setBackground(background);
        cell.setTextColor(textColor);

        // Days that only carry a mood, symptom or note still deserve a subtle marker.
        CycleLog log = findLog(date);
        if (log != null && !log.hasPeriod() && !log.isEmpty()) {
            GradientDrawable dot = new GradientDrawable();
            dot.setShape(GradientDrawable.OVAL);
            dot.setColor(IntimacyUi.themeColor(requireContext(),
                    R.attr.velvetAccent, 0xFF7A3B5E));
            int size = dp(4);
            dot.setSize(size, size);
            cell.setCompoundDrawablesWithIntrinsicBounds(null, null, null, dot);
            cell.setCompoundDrawablePadding(dp(1));
        }

        if (date.isAfter(today) && log == null) {
            cell.setEnabled(false);
            cell.setAlpha(0.55f);
            return cell;
        }
        cell.setOnClickListener(v -> {
            HapticHelper.tick(v);
            openLog(date);
        });
        return cell;
    }

    private void openLog(LocalDate date) {
        CycleLog existing = findLog(date);
        if (date.isAfter(LocalDate.now()) && existing == null) return;
        CycleLogDialogFragment.newInstance(date, existing)
                .show(getChildFragmentManager(), CycleLogDialogFragment.TAG);
    }

    @Nullable
    private CycleLog findLog(LocalDate date) {
        String iso = date.toString();
        for (CycleLog log : logs) {
            if (log != null && iso.equals(log.dateIso)) return log;
        }
        return null;
    }

    private void showSettings() {
        DialogCycleSettingsBinding dialogBinding =
                DialogCycleSettingsBinding.inflate(getLayoutInflater());
        dialogBinding.editCycleLength.setText(
                String.valueOf(container.intimacyRepository.getCycleLength()));
        dialogBinding.editPeriodLength.setText(
                String.valueOf(container.intimacyRepository.getPeriodLength()));

        androidx.appcompat.app.AlertDialog dialog = new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.cycle_settings_title)
                .setView(dialogBinding.getRoot())
                .setNegativeButton(R.string.cycle_cancel, null)
                .setPositiveButton(R.string.cycle_save, null)
                .create();
        dialog.setOnShowListener(ignored -> dialog.getButton(
                androidx.appcompat.app.AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            Integer cycle = parseInt(dialogBinding.editCycleLength.getText());
            Integer period = parseInt(dialogBinding.editPeriodLength.getText());
            if (cycle == null || cycle < CyclePredictor.MIN_CYCLE
                    || cycle > CyclePredictor.MAX_CYCLE
                    || period == null || period < 1 || period > 10) {
                android.widget.Toast.makeText(requireContext(),
                        getString(R.string.cycle_settings_invalid,
                                CyclePredictor.MIN_CYCLE, CyclePredictor.MAX_CYCLE, 1, 10),
                        android.widget.Toast.LENGTH_LONG).show();
                return;
            }
            container.intimacyRepository.setCycleLength(cycle);
            container.intimacyRepository.setPeriodLength(period);
            dialog.dismiss();
            loadLogs();
        }));
        dialog.show();
    }

    private static Integer parseInt(CharSequence text) {
        if (text == null) return null;
        try {
            return Integer.parseInt(text.toString().trim());
        } catch (NumberFormatException e) {
            return null;
        }
    }

    private int dp(int value) {
        return Math.round(getResources().getDisplayMetrics().density * value);
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        binding = null;
    }
}
