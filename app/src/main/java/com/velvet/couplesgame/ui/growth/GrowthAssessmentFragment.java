package com.velvet.couplesgame.ui.growth;

import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.navigation.Navigation;
import com.google.android.material.button.MaterialButton;
import com.google.android.material.progressindicator.LinearProgressIndicator;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.growth.GrowthScoring;
import com.velvet.couplesgame.core.i18n.AssetContentLoader;
import com.velvet.couplesgame.databinding.FragmentGrowthAssessmentBinding;
import com.velvet.couplesgame.ui.common.HapticHelper;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** One-question-at-a-time check-in for a single growth set. */
public class GrowthAssessmentFragment extends Fragment {

    public static final String ARG_SET_ID = "set_id";

    private static final String STATE_ANSWERS = "assessment_answers";
    private static final String STATE_INDEX = "assessment_index";
    private static final String STATE_RESULT = "assessment_result";

    private FragmentGrowthAssessmentBinding binding;
    private AppContainer container;
    private AssetContentLoader.GrowthSetDto growthSet;
    private List<AssetContentLoader.AssessmentOptionDto> options;
    private List<AssetContentLoader.DimensionDto> dimensions;
    private List<AssetContentLoader.BandDto> bands;

    private final List<Integer> answers = new ArrayList<>();
    private int currentIndex;
    private boolean showingResult;
    private long lastTapAt;

    private int[] restoredAnswers;
    private int restoredIndex;
    private boolean restoredResult;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup parent,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentGrowthAssessmentBinding.inflate(inflater, parent, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();

        if (savedInstanceState != null) {
            restoredAnswers = savedInstanceState.getIntArray(STATE_ANSWERS);
            restoredIndex = savedInstanceState.getInt(STATE_INDEX, 0);
            restoredResult = savedInstanceState.getBoolean(STATE_RESULT, false);
        }

        binding.btnOption1.setOnClickListener(v -> choose(0));
        binding.btnOption2.setOnClickListener(v -> choose(1));
        binding.btnOption3.setOnClickListener(v -> choose(2));
        binding.btnOption4.setOnClickListener(v -> choose(3));
        binding.btnAssessmentRetake.setOnClickListener(v -> {
            HapticHelper.tick(v);
            resetState();
            renderQuestion();
        });
        binding.btnAssessmentDone.setOnClickListener(v -> {
            HapticHelper.tick(v);
            Navigation.findNavController(v).navigateUp();
        });

        loadContent();
    }

    private void loadContent() {
        Bundle args = getArguments();
        String setId = args != null ? args.getString(ARG_SET_ID) : null;
        container.ioExecutor.execute(() -> {
            AssetContentLoader.GrowthHubRootDto hub = container.assetLoader.loadGrowthHub();
            if (!isAdded()) return;
            requireActivity().runOnUiThread(() -> {
                if (binding == null) return;
                growthSet = findSet(hub, setId);
                options = hub != null ? hub.options : null;
                dimensions = hub != null ? hub.dimensions : null;
                bands = hub != null ? hub.bands : null;
                if (growthSet == null || growthSet.questions == null
                        || growthSet.questions.isEmpty()
                        || options == null || options.isEmpty()) {
                    Navigation.findNavController(binding.getRoot()).navigateUp();
                    return;
                }
                binding.tvAssessmentIntro.setText(growthSet.intro);
                if (restoredAnswers != null
                        && restoredAnswers.length == growthSet.questions.size()) {
                    answers.clear();
                    for (int value : restoredAnswers) answers.add(value);
                    currentIndex = Math.min(restoredIndex, growthSet.questions.size() - 1);
                    if (restoredResult) {
                        showResult(false);
                    } else {
                        renderQuestion();
                    }
                } else {
                    resetState();
                    renderQuestion();
                }
            });
        });
    }

    private static AssetContentLoader.GrowthSetDto findSet(
            AssetContentLoader.GrowthHubRootDto hub, String setId) {
        if (hub == null || hub.sets == null || setId == null) return null;
        for (AssetContentLoader.GrowthSetDto set : hub.sets) {
            if (set != null && setId.equals(set.id)) return set;
        }
        return null;
    }

    private void resetState() {
        answers.clear();
        if (growthSet != null) {
            for (int i = 0; i < growthSet.questions.size(); i++) answers.add(-1);
        }
        currentIndex = 0;
        showingResult = false;
    }

    private void choose(int optionIndex) {
        if (growthSet == null || showingResult) return;
        if (currentIndex < 0 || currentIndex >= answers.size()) return;
        if (options == null || optionIndex >= options.size()) return;
        long now = System.currentTimeMillis();
        if (now - lastTapAt < 300L) return;
        lastTapAt = now;
        HapticHelper.tick(binding.getRoot());
        answers.set(currentIndex, optionIndex);
        currentIndex++;
        if (currentIndex >= growthSet.questions.size()) {
            showResult(true);
        } else {
            renderQuestion();
        }
    }

    private void renderQuestion() {
        if (binding == null || growthSet == null || options == null) return;
        showingResult = false;
        binding.layoutResult.setVisibility(View.GONE);
        binding.layoutQuestion.setVisibility(View.VISIBLE);

        binding.tvAssessmentProgress.setText(getString(
                R.string.growth_assessment_progress_fmt,
                currentIndex + 1,
                growthSet.questions.size()
        ));
        AssetContentLoader.AssessmentQuestionDto question =
                growthSet.questions.get(currentIndex);
        binding.tvAssessmentQuestion.setText(question != null ? question.text : "");

        MaterialButton[] buttons = {
                binding.btnOption1, binding.btnOption2, binding.btnOption3, binding.btnOption4
        };
        for (int i = 0; i < buttons.length; i++) {
            if (i < options.size()) {
                AssetContentLoader.AssessmentOptionDto option = options.get(i);
                buttons[i].setVisibility(View.VISIBLE);
                buttons[i].setText(option != null ? option.label : "");
            } else {
                buttons[i].setVisibility(View.GONE);
            }
        }
    }

    private void showResult(boolean persist) {
        if (binding == null || growthSet == null || options == null) return;
        showingResult = true;

        List<Integer> optionScores = new ArrayList<>();
        for (AssetContentLoader.AssessmentOptionDto option : options) {
            optionScores.add(option != null ? option.score : 0);
        }
        int total = 0;
        for (int answer : answers) {
            if (answer >= 0 && answer < optionScores.size()) {
                total += optionScores.get(answer);
            }
        }
        Map<String, Integer> dimensionScores =
                GrowthScoring.dimensionScores(growthSet.questions, answers, optionScores);
        if (persist) {
            container.growthProgressStore.saveAssessmentResult(growthSet.id, total, dimensionScores);
        }

        int optionMax = 0;
        for (Integer score : optionScores) {
            if (score != null) optionMax = Math.max(optionMax, score);
        }
        int totalMax = growthSet.questions.size() * optionMax;
        AssetContentLoader.BandDto band = GrowthScoring.pickBand(bands, total);

        binding.layoutQuestion.setVisibility(View.GONE);
        binding.layoutResult.setVisibility(View.VISIBLE);
        binding.tvBandTitle.setText(band != null && band.title != null ? band.title : "");
        binding.tvBandBody.setText(band != null && band.body != null ? band.body : "");
        binding.tvTotalScore.setText(getString(
                R.string.growth_assessment_progress_fmt, total, totalMax));

        int optionMaxFinal = optionMax;
        bindDimensionRow(0, binding.rowDim1, binding.tvDimName1, binding.tvDimValue1,
                binding.progressDim1, dimensionScores, optionMaxFinal);
        bindDimensionRow(1, binding.rowDim2, binding.tvDimName2, binding.tvDimValue2,
                binding.progressDim2, dimensionScores, optionMaxFinal);
        bindDimensionRow(2, binding.rowDim3, binding.tvDimName3, binding.tvDimValue3,
                binding.progressDim3, dimensionScores, optionMaxFinal);

        if (binding.scrollAssessment != null) {
            binding.scrollAssessment.post(() -> binding.scrollAssessment.scrollTo(0, 0));
        }
    }

    private void bindDimensionRow(int index, View row, TextView name, TextView value,
                                  LinearProgressIndicator progress,
                                  Map<String, Integer> scores, int optionMax) {
        if (dimensions == null || index >= dimensions.size()) {
            row.setVisibility(View.GONE);
            return;
        }
        AssetContentLoader.DimensionDto dimension = dimensions.get(index);
        row.setVisibility(View.VISIBLE);
        name.setText(dimension.label);

        Integer score = scores.get(dimension.id);
        int safeScore = score != null ? score : 0;
        int max = GrowthScoring.maxDimensionScore(
                growthSet.questions, dimension.id, optionMax);
        value.setText(getString(R.string.growth_assessment_progress_fmt, safeScore, max));
        progress.setMax(Math.max(1, max));
        progress.setProgressCompat(safeScore, true);
    }

    @Override
    public void onSaveInstanceState(@NonNull Bundle outState) {
        super.onSaveInstanceState(outState);
        int[] array = new int[answers.size()];
        for (int i = 0; i < answers.size(); i++) array[i] = answers.get(i);
        outState.putIntArray(STATE_ANSWERS, array);
        outState.putInt(STATE_INDEX, currentIndex);
        outState.putBoolean(STATE_RESULT, showingResult);
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        binding = null;
    }
}
