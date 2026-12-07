package com.velvet.couplesgame.ui.vault;

import android.Manifest;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.Toast;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.camera.core.AspectRatio;
import androidx.camera.core.CameraSelector;
import androidx.camera.core.ImageCapture;
import androidx.camera.core.ImageCaptureException;
import androidx.camera.core.Preview;
import androidx.camera.lifecycle.ProcessCameraProvider;
import androidx.camera.view.PreviewView;
import androidx.camera.video.FileOutputOptions;
import androidx.camera.video.PendingRecording;
import androidx.camera.video.Quality;
import androidx.camera.video.QualitySelector;
import androidx.camera.video.Recorder;
import androidx.camera.video.Recording;
import androidx.camera.video.VideoCapture;
import androidx.camera.video.VideoRecordEvent;
import androidx.core.content.ContextCompat;
import androidx.fragment.app.Fragment;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.vault.VaultMediaProcessor;
import com.velvet.couplesgame.core.vault.VaultRepository;
import com.velvet.couplesgame.databinding.FragmentVaultCameraBinding;
import com.velvet.couplesgame.ui.common.HapticHelper;
import java.io.File;
import java.util.UUID;

/**
 * In-app encrypted camera. Photos and videos are written to an app-private temp file,
 * encrypted into the vault immediately, and the temp file is overwritten and deleted.
 * Nothing is ever handed to the system camera or gallery.
 */
public class VaultCameraFragment extends Fragment {

    public static final String ARG_ALBUM_ID = "albumId";

    private FragmentVaultCameraBinding binding;
    private VaultRepository repository;
    private long albumId = -1L;

    private ProcessCameraProvider cameraProvider;
    private ImageCapture imageCapture;
    private VideoCapture<Recorder> videoCapture;
    private Recording recording;
    private boolean audioAvailable;
    private boolean busy;

    private final ActivityResultLauncher<String[]> permissionLauncher =
            registerForActivityResult(new ActivityResultContracts.RequestMultiplePermissions(),
                    result -> {
                        boolean cameraGranted = Boolean.TRUE.equals(
                                result.get(Manifest.permission.CAMERA));
                        audioAvailable = Boolean.TRUE.equals(
                                result.get(Manifest.permission.RECORD_AUDIO));
                        if (!cameraGranted) {
                            Toast.makeText(requireContext(), R.string.vault_camera_permission,
                                    Toast.LENGTH_LONG).show();
                            requireActivity().getOnBackPressedDispatcher().onBackPressed();
                            return;
                        }
                        startCamera();
                    });

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup parent,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentVaultCameraBinding.inflate(inflater, parent, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        requireActivity().getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        AppContainer container = ((CouplesGameApp) requireActivity().getApplication())
                .getContainer();
        repository = container.vaultRepository;
        Bundle args = getArguments();
        albumId = args == null ? -1L : args.getLong(ARG_ALBUM_ID, -1L);

        binding.btnCamCapture.setOnClickListener(v -> {
            HapticHelper.tick(v);
            takePhoto();
        });
        binding.btnCamRecord.setOnClickListener(v -> {
            HapticHelper.tick(v);
            toggleRecording();
        });
        binding.btnCamClose.setOnClickListener(v -> {
            HapticHelper.tick(v);
            requireActivity().getOnBackPressedDispatcher().onBackPressed();
        });

        permissionLauncher.launch(new String[]{
                Manifest.permission.CAMERA, Manifest.permission.RECORD_AUDIO});
    }

    @Override
    public void onResume() {
        super.onResume();
        // The album clears FLAG_SECURE while navigating away; the camera always restores it.
        requireActivity().getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
    }

    private void startCamera() {
        if (binding == null) return;
        com.google.common.util.concurrent.ListenableFuture<ProcessCameraProvider> future =
                ProcessCameraProvider.getInstance(requireContext());
        future.addListener(() -> {
            try {
                cameraProvider = future.get();
                bindUseCases();
            } catch (Exception e) {
                Toast.makeText(requireContext(), R.string.vault_camera_failed,
                        Toast.LENGTH_SHORT).show();
            }
        }, ContextCompat.getMainExecutor(requireContext()));
    }

    private void bindUseCases() {
        if (binding == null || cameraProvider == null) return;
        int rotation = 0;
        if (binding.previewView.getDisplay() != null) {
            rotation = binding.previewView.getDisplay().getRotation();
        }
        binding.previewView.setScaleType(PreviewView.ScaleType.FIT_CENTER);

        // Keep preview, still capture and video on the same 16:9 framing. FIT_CENTER
        // letterboxes instead of cropping or stretching the preview.
        Preview preview = new Preview.Builder()
                .setTargetAspectRatio(AspectRatio.RATIO_16_9)
                .setTargetRotation(rotation)
                .build();
        preview.setSurfaceProvider(binding.previewView.getSurfaceProvider());

        imageCapture = new ImageCapture.Builder()
                .setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY)
                .setTargetAspectRatio(AspectRatio.RATIO_16_9)
                .setTargetRotation(rotation)
                .build();

        Recorder recorder = new Recorder.Builder()
                .setQualitySelector(QualitySelector.from(Quality.HD))
                .build();
        videoCapture = VideoCapture.withOutput(recorder);

        cameraProvider.unbindAll();
        try {
            cameraProvider.bindToLifecycle(getViewLifecycleOwner(),
                    CameraSelector.DEFAULT_BACK_CAMERA, preview, imageCapture, videoCapture);
        } catch (Exception e) {
            // Some devices cannot bind photo and video use cases together; photos still work.
            videoCapture = null;
            cameraProvider.bindToLifecycle(getViewLifecycleOwner(),
                    CameraSelector.DEFAULT_BACK_CAMERA, preview, imageCapture);
        }
        binding.btnCamRecord.setEnabled(videoCapture != null);
    }

    private void takePhoto() {
        if (busy || imageCapture == null || binding == null) return;
        busy = true;
        binding.pbCamImport.setVisibility(View.VISIBLE);
        File temp = newTempFile(".jpg");
        ImageCapture.OutputFileOptions options =
                new ImageCapture.OutputFileOptions.Builder(temp).build();
        imageCapture.takePicture(options, ContextCompat.getMainExecutor(requireContext()),
                new ImageCapture.OnImageSavedCallback() {
                    @Override
                    public void onImageSaved(@NonNull ImageCapture.OutputFileResults output) {
                        importCapture(temp, false);
                    }

                    @Override
                    public void onError(@NonNull ImageCaptureException exception) {
                        busy = false;
                        if (binding != null) binding.pbCamImport.setVisibility(View.GONE);
                        VaultMediaProcessor.shred(temp);
                        showToast(R.string.vault_camera_failed);
                    }
                });
    }

    private void toggleRecording() {
        if (binding == null) return;
        if (recording != null) {
            recording.stop();
            return;
        }
        if (busy || videoCapture == null) return;

        File temp = newTempFile(".mp4");
        FileOutputOptions options = new FileOutputOptions.Builder(temp).build();
        try {
            PendingRecording pending = videoCapture.getOutput()
                    .prepareRecording(requireContext(), options);
            if (audioAvailable) {
                pending = pending.withAudioEnabled();
            } else {
                showToast(R.string.vault_camera_muted);
            }
            recording = pending.start(ContextCompat.getMainExecutor(requireContext()), event -> {
                        if (event instanceof VideoRecordEvent.Finalize) {
                            recording = null;
                            updateRecordButton(false);
                            VideoRecordEvent.Finalize finalized = (VideoRecordEvent.Finalize) event;
                            if (finalized.hasError()) {
                                VaultMediaProcessor.shred(temp);
                                showToast(R.string.vault_camera_failed);
                            } else {
                                busy = true;
                                importCapture(temp, true);
                            }
                        }
                    });
            updateRecordButton(true);
        } catch (Exception e) {
            VaultMediaProcessor.shred(temp);
            showToast(R.string.vault_camera_failed);
        }
    }

    private void updateRecordButton(boolean recordingNow) {
        if (binding == null) return;
        binding.btnCamRecord.setText(recordingNow
                ? R.string.vault_camera_stop : R.string.vault_camera_record);
    }

    private void importCapture(File temp, boolean video) {
        if (binding != null) binding.pbCamImport.setVisibility(View.VISIBLE);
        repository.importTempFile(albumId, temp, video, (imported, failed) -> {
            busy = false;
            if (binding == null) return;
            binding.pbCamImport.setVisibility(View.GONE);
            if (failed > 0 || imported.isEmpty()) {
                showToast(R.string.vault_camera_failed);
            } else {
                showToast(R.string.vault_camera_saved);
                HapticHelper.confirm(binding.getRoot());
            }
        });
    }

    private File newTempFile(String suffix) {
        File dir = new File(requireContext().getFilesDir(), "velvet_vault/tmp");
        if (!dir.exists()) dir.mkdirs();
        return new File(dir, "capture_" + UUID.randomUUID() + suffix);
    }

    private void showToast(int messageRes) {
        if (!isAdded()) return;
        Toast.makeText(requireContext(), messageRes, Toast.LENGTH_SHORT).show();
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        if (recording != null) {
            recording.stop();
            recording = null;
        }
        if (cameraProvider != null) {
            cameraProvider.unbindAll();
            cameraProvider = null;
        }
        binding = null;
    }
}
