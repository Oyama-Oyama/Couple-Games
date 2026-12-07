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
import com.velvet.couplesgame.core.i18n.AssetContentLoader;
import com.velvet.couplesgame.databinding.FragmentGrowthCourseBinding;
import com.velvet.couplesgame.databinding.ItemGrowthLessonBinding;
import com.velvet.couplesgame.ui.common.HapticHelper;
import java.util.List;

/** Read-only short course with a per-lesson "done" checkbox stored locally. */
public class GrowthCourseFragment extends Fragment {

    public static final String ARG_COURSE_ID = "course_id";

    private FragmentGrowthCourseBinding binding;
    private AppContainer container;
    private AssetContentLoader.CourseDto course;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup parent,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentGrowthCourseBinding.inflate(inflater, parent, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();

        Bundle args = getArguments();
        String courseId = args != null ? args.getString(ARG_COURSE_ID) : null;
        loadContent(courseId);
    }

    private void loadContent(String courseId) {
        container.ioExecutor.execute(() -> {
            AssetContentLoader.GrowthHubRootDto hub = container.assetLoader.loadGrowthHub();
            if (!isAdded()) return;
            requireActivity().runOnUiThread(() -> {
                if (binding == null) return;
                course = findCourse(hub, courseId);
                if (course == null) {
                    Navigation.findNavController(binding.getRoot()).navigateUp();
                    return;
                }
                renderCourse();
            });
        });
    }

    private static AssetContentLoader.CourseDto findCourse(
            AssetContentLoader.GrowthHubRootDto hub, String courseId) {
        if (hub == null || hub.sets == null || courseId == null) return null;
        for (AssetContentLoader.GrowthSetDto set : hub.sets) {
            if (set == null || set.courses == null) continue;
            for (AssetContentLoader.CourseDto candidate : set.courses) {
                if (candidate != null && courseId.equals(candidate.id)) return candidate;
            }
        }
        return null;
    }

    private void renderCourse() {
        binding.tvCourseTitle.setText(course.title);
        binding.tvCourseSubtitle.setText(course.subtitle);
        renderLessons();
        updateProgress();
    }

    private void renderLessons() {
        LayoutInflater inflater = LayoutInflater.from(requireContext());
        binding.layoutLessons.removeAllViews();
        if (course.lessons == null) return;
        for (AssetContentLoader.LessonDto lesson : course.lessons) {
            if (lesson == null) continue;
            ItemGrowthLessonBinding card =
                    ItemGrowthLessonBinding.inflate(inflater, binding.layoutLessons, false);
            card.tvLessonTitle.setText(lesson.title);
            card.tvLessonBody.setText(lesson.body);

            boolean hasAction = lesson.action != null && !lesson.action.isEmpty();
            card.tvLessonActionLabel.setVisibility(hasAction ? View.VISIBLE : View.GONE);
            card.tvLessonAction.setVisibility(hasAction ? View.VISIBLE : View.GONE);
            card.tvLessonAction.setText(hasAction ? lesson.action : "");

            card.cbLessonDone.setOnCheckedChangeListener(null);
            card.cbLessonDone.setChecked(
                    container.growthProgressStore.isLessonComplete(course.id, lesson.id));
            card.cbLessonDone.setOnCheckedChangeListener((btn, checked) -> {
                HapticHelper.tick(btn);
                container.growthProgressStore.setLessonComplete(course.id, lesson.id, checked);
                updateProgress();
            });
            binding.layoutLessons.addView(card.getRoot());
        }
    }

    private void updateProgress() {
        if (binding == null || course == null) return;
        List<String> ids = GrowthHubFragment.lessonIds(course);
        int done = container.growthProgressStore.countCompletedLessons(course.id, ids);
        binding.tvCourseProgress.setText(getString(
                R.string.growth_course_progress_fmt, done, ids.size()));
        boolean complete = !ids.isEmpty() && done == ids.size();
        binding.tvCourseComplete.setVisibility(complete ? View.VISIBLE : View.GONE);
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        binding = null;
    }
}
