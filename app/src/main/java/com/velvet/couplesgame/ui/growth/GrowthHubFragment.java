package com.velvet.couplesgame.ui.growth;

import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.navigation.Navigation;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.growth.GrowthScoring;
import com.velvet.couplesgame.core.i18n.AssetContentLoader;
import com.velvet.couplesgame.databinding.FragmentGrowthHubBinding;
import com.velvet.couplesgame.databinding.ItemGrowthSetBinding;
import com.velvet.couplesgame.ui.common.HapticHelper;
import java.util.ArrayList;
import java.util.List;

/** Lists the ten independent growth sets, each with a check-in and a short course. */
public class GrowthHubFragment extends Fragment {

    private FragmentGrowthHubBinding binding;
    private AppContainer container;
    private AssetContentLoader.GrowthHubRootDto hub;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup parent,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentGrowthHubBinding.inflate(inflater, parent, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();
        loadContent();
    }

    @Override
    public void onResume() {
        super.onResume();
        if (hub != null) render();
    }

    private void loadContent() {
        container.ioExecutor.execute(() -> {
            AssetContentLoader.GrowthHubRootDto loaded = container.assetLoader.loadGrowthHub();
            if (!isAdded()) return;
            requireActivity().runOnUiThread(() -> {
                if (binding == null) return;
                hub = loaded;
                render();
            });
        });
    }

    private void render() {
        if (binding == null || hub == null) return;
        LayoutInflater inflater = LayoutInflater.from(requireContext());
        binding.layoutSets.removeAllViews();
        if (hub.sets == null) return;

        int optionMax = maxOptionScore(hub.options);
        for (AssetContentLoader.GrowthSetDto set : hub.sets) {
            if (set == null) continue;
            ItemGrowthSetBinding card =
                    ItemGrowthSetBinding.inflate(inflater, binding.layoutSets, false);
            card.tvSetTitle.setText(set.title);
            card.tvSetSubtitle.setText(set.subtitle);

            int totalMax = (set.questions != null ? set.questions.size() : 0) * optionMax;
            if (container.growthProgressStore.hasAssessment(set.id)) {
                int total = container.growthProgressStore.getLastTotal(set.id);
                AssetContentLoader.BandDto band =
                        GrowthScoring.pickBand(hub.bands, total);
                card.tvSetStatus.setText(getString(
                        R.string.growth_assessment_last_fmt,
                        total,
                        totalMax,
                        band != null && band.title != null ? band.title : ""
                ));
            } else {
                card.tvSetStatus.setText(R.string.growth_assessment_not_taken);
            }

            card.btnSetAssess.setOnClickListener(v -> {
                HapticHelper.tick(v);
                Bundle args = new Bundle();
                args.putString(GrowthAssessmentFragment.ARG_SET_ID, set.id);
                Navigation.findNavController(v).navigate(R.id.nav_growth_assessment, args);
            });

            AssetContentLoader.CourseDto course = firstCourse(set);
            if (course == null) {
                card.btnSetCourse.setVisibility(View.GONE);
            } else {
                List<String> lessonIds = lessonIds(course);
                int done = container.growthProgressStore.countCompletedLessons(
                        course.id, lessonIds);
                card.btnSetCourse.setText(getString(R.string.growth_course_short)
                        + " " + done + "/" + lessonIds.size());
                card.btnSetCourse.setOnClickListener(v -> {
                    HapticHelper.tick(v);
                    Bundle args = new Bundle();
                    args.putString(GrowthCourseFragment.ARG_COURSE_ID, course.id);
                    Navigation.findNavController(v).navigate(R.id.nav_growth_course, args);
                });
            }
            binding.layoutSets.addView(card.getRoot());
        }
    }

    private static AssetContentLoader.CourseDto firstCourse(AssetContentLoader.GrowthSetDto set) {
        if (set == null || set.courses == null || set.courses.isEmpty()) return null;
        return set.courses.get(0);
    }

    private static int maxOptionScore(List<AssetContentLoader.AssessmentOptionDto> options) {
        int max = 0;
        if (options != null) {
            for (AssetContentLoader.AssessmentOptionDto option : options) {
                if (option != null) max = Math.max(max, option.score);
            }
        }
        return max;
    }

    static List<String> lessonIds(AssetContentLoader.CourseDto course) {
        List<String> ids = new ArrayList<>();
        if (course != null && course.lessons != null) {
            for (AssetContentLoader.LessonDto lesson : course.lessons) {
                if (lesson != null && lesson.id != null) ids.add(lesson.id);
            }
        }
        return ids;
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        binding = null;
    }
}
