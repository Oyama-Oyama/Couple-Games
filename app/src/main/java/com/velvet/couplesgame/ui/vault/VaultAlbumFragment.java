package com.velvet.couplesgame.ui.vault;

import android.content.IntentSender;
import android.net.Uri;
import android.os.Bundle;
import android.view.WindowManager;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Toast;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.IntentSenderRequest;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.navigation.Navigation;
import androidx.recyclerview.widget.GridLayoutManager;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.vault.VaultAlbum;
import com.velvet.couplesgame.core.vault.VaultItem;
import com.velvet.couplesgame.core.vault.VaultRepository;
import com.velvet.couplesgame.core.vault.VaultSystemMediaDeleter;
import com.velvet.couplesgame.databinding.FragmentVaultAlbumBinding;
import com.velvet.couplesgame.ui.common.HapticHelper;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;

/** One private sub-album: import, camera, export and delete. */
public class VaultAlbumFragment extends Fragment {

    public static final String ARG_ALBUM_ID = "albumId";

    private FragmentVaultAlbumBinding binding;
    private AppContainer container;
    private VaultRepository repository;
    private VaultItemAdapter itemAdapter;
    private VaultAlbum album;
    private long albumId = -1L;
    private boolean albumAuthorized;
    private boolean passwordPromptShown;
    private boolean importCompressed;

    private final Deque<VaultItem> exportQueue = new ArrayDeque<>();
    private VaultItem exportingItem;
    private List<Uri> pendingGalleryUris = new ArrayList<>();

    private final ActivityResultLauncher<String[]> importLauncher =
            registerForActivityResult(new ActivityResultContracts.OpenMultipleDocuments(),
                    uris -> {
                        container.vaultSession.endSystemFlow();
                        if (uris == null || uris.isEmpty()) return;
                        importUris(uris);
                    });

    private final ActivityResultLauncher<String[]> permissionLauncher =
            registerForActivityResult(new ActivityResultContracts.RequestMultiplePermissions(),
                    result -> {
                        container.vaultSession.endSystemFlow();
                        if (VaultSystemMediaDeleter.hasPermissions(requireContext())) {
                            performOriginalDelete();
                        } else {
                            Toast.makeText(requireContext(), R.string.vault_permission_denied,
                                    Toast.LENGTH_SHORT).show();
                        }
                    });

    private final ActivityResultLauncher<IntentSenderRequest> deleteOriginalsLauncher =
            registerForActivityResult(new ActivityResultContracts.StartIntentSenderForResult(),
                    result -> {
                        container.vaultSession.endSystemFlow();
                        Toast.makeText(requireContext(),
                                R.string.vault_delete_source_done, Toast.LENGTH_SHORT).show();
                    });

    private final ActivityResultLauncher<String> exportLauncher =
            registerForActivityResult(new ActivityResultContracts.CreateDocument(
                    "application/octet-stream"), uri -> {
                        container.vaultSession.endSystemFlow();
                        VaultItem item = exportingItem;
                        exportingItem = null;
                        if (uri == null || item == null) {
                            exportQueue.clear();
                            return;
                        }
                        repository.exportToUri(item, uri, ok -> {
                            if (!isAdded()) return;
                            Toast.makeText(requireContext(),
                                    ok ? R.string.vault_export_done : R.string.vault_export_failed,
                                    Toast.LENGTH_SHORT).show();
                            startNextExport();
                        });
                    });

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup parent,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentVaultAlbumBinding.inflate(inflater, parent, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        requireActivity().getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();
        repository = container.vaultRepository;
        Bundle args = getArguments();
        albumId = args == null ? -1L : args.getLong(ARG_ALBUM_ID, -1L);

        itemAdapter = new VaultItemAdapter(repository, new VaultItemAdapter.Listener() {
            @Override
            public void onItemClick(VaultItem item) {
                if (itemAdapter.isSelectionMode()) {
                    itemAdapter.toggleSelection(item);
                    updateSelectionUi();
                } else {
                    openViewer(item);
                }
            }

            @Override
            public void onItemLongClick(VaultItem item) {
                HapticHelper.tick(binding.getRoot());
                itemAdapter.toggleSelection(item);
                updateSelectionUi();
            }
        });
        binding.rvVaultItems.setLayoutManager(new GridLayoutManager(requireContext(), 3));
        binding.rvVaultItems.setAdapter(itemAdapter);

        binding.btnVaultImport.setOnClickListener(v -> {
            HapticHelper.tick(v);
            showImportQualityDialog();
        });
        binding.btnVaultCamera.setOnClickListener(v -> {
            HapticHelper.tick(v);
            Bundle cameraArgs = new Bundle();
            cameraArgs.putLong(VaultCameraFragment.ARG_ALBUM_ID, albumId);
            Navigation.findNavController(v)
                    .navigate(R.id.action_vault_album_to_camera, cameraArgs);
        });
        binding.btnVaultSelect.setOnClickListener(v -> {
            HapticHelper.tick(v);
            itemAdapter.setSelectionMode(!itemAdapter.isSelectionMode());
            updateSelectionUi();
        });
        binding.btnVaultExport.setOnClickListener(v -> {
            HapticHelper.tick(v);
            startExportSelection();
        });
        binding.btnVaultDelete.setOnClickListener(v -> {
            HapticHelper.tick(v);
            confirmDeleteSelection();
        });

        getChildFragmentManager().setFragmentResultListener(VaultViewerFragment.RESULT_KEY,
                getViewLifecycleOwner(), (key, result) -> reloadItems());

        loadAlbum();
    }

    @Override
    public void onResume() {
        super.onResume();
        if (container != null) container.vaultSession.endAllSystemFlows();
        if (repository == null || album == null) return;
        if (album.hasPassword && !repository.session().isUnlocked(album.id)) {
            requestAlbumUnlock();
        } else {
            albumAuthorized = true;
            reloadItems();
        }
    }

    private void loadAlbum() {
        if (albumId <= 0) {
            if (isAdded()) requireActivity().getOnBackPressedDispatcher().onBackPressed();
            return;
        }
        binding.getRoot().setVisibility(View.INVISIBLE);
        repository.loadAlbum(albumId, loaded -> {
            if (binding == null) return;
            if (loaded == null) {
                navigateBack();
                return;
            }
            album = loaded;
            binding.tvVaultAlbumInfo.setText(getString(R.string.vault_album_meta_fmt,
                    loaded.itemCount));
            if (loaded.hasPassword && !repository.session().isUnlocked(loaded.id)) {
                requestAlbumUnlock();
            } else {
                albumAuthorized = true;
                binding.getRoot().setVisibility(View.VISIBLE);
                reloadItems();
            }
        });
    }

    private void requestAlbumUnlock() {
        if (binding == null || album == null || passwordPromptShown) return;
        albumAuthorized = false;
        binding.getRoot().setVisibility(View.INVISIBLE);
        itemAdapter.submit(new ArrayList<>());
        passwordPromptShown = true;
        VaultDialogs.promptPassword(this, getString(R.string.vault_album_password_title),
                "", password -> repository.verifyAlbumPassword(album.id, password, ok -> {
                    passwordPromptShown = false;
                    if (!isAdded()) return;
                    if (!Boolean.TRUE.equals(ok)) {
                        Toast.makeText(requireContext(), R.string.vault_album_password_wrong,
                                Toast.LENGTH_SHORT).show();
                        navigateBack();
                        return;
                    }
                    albumAuthorized = true;
                    if (binding != null) {
                        binding.getRoot().setVisibility(View.VISIBLE);
                        reloadItems();
                    }
                }), () -> {
                    passwordPromptShown = false;
                    navigateBack();
                });
    }

    private void reloadItems() {
        if (binding == null || albumId <= 0 || !albumAuthorized
                || (album != null && album.hasPassword
                && !repository.session().isUnlocked(album.id))) return;
        repository.loadItems(albumId, items -> {
            if (binding == null || !albumAuthorized) return;
            itemAdapter.submit(items);
            binding.tvVaultEmpty.setVisibility(items.isEmpty()
                    && !itemAdapter.isSelectionMode() ? View.VISIBLE : View.GONE);
            binding.tvVaultAlbumInfo.setText(getString(R.string.vault_album_meta_fmt,
                    items.size()));
            updateSelectionUi();
        });
    }

    private void updateSelectionUi() {
        if (binding == null) return;
        int count = itemAdapter.selectedCount();
        boolean hasSelection = count > 0;
        binding.btnVaultExport.setEnabled(hasSelection);
        binding.btnVaultDelete.setEnabled(hasSelection);
        binding.btnVaultSelect.setText(itemAdapter.isSelectionMode()
                ? R.string.vault_cancel : R.string.vault_select);
        binding.tvVaultAlbumInfo.setText(hasSelection
                ? getString(R.string.vault_selected_fmt, count)
                : getString(R.string.vault_album_meta_fmt, itemAdapter.getItemCount()));
        binding.tvVaultEmpty.setVisibility(itemAdapter.getItemCount() == 0
                && !itemAdapter.isSelectionMode() ? View.VISIBLE : View.GONE);
    }

    private void openViewer(VaultItem item) {
        if (!albumAuthorized || (album != null && album.hasPassword
                && !repository.session().isUnlocked(album.id))) {
            return;
        }
        VaultViewerFragment.newInstance(item.id)
                .show(getChildFragmentManager(), VaultViewerFragment.TAG);
    }

    private void navigateBack() {
        if (isAdded()) {
            requireActivity().getOnBackPressedDispatcher().onBackPressed();
        }
    }

    // ------------------------------------------------------------------ import

    private void showImportQualityDialog() {
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.vault_import_quality_title)
                .setMessage(R.string.vault_import_quality_msg)
                .setNegativeButton(R.string.vault_import_compress,
                        (dialog, which) -> {
                            importCompressed = true;
                            container.vaultSession.beginSystemFlow();
                            importLauncher.launch(new String[]{"image/*", "video/*"});
                        })
                .setPositiveButton(R.string.vault_import_original,
                        (dialog, which) -> {
                            importCompressed = false;
                            container.vaultSession.beginSystemFlow();
                            importLauncher.launch(new String[]{"image/*", "video/*"});
                        })
                .show();
    }

    private void importUris(List<Uri> uris) {
        setBusy(true);
        repository.importUris(albumId, uris, importCompressed, (imported, failed) -> {
            if (binding == null) return;
            setBusy(false);
            reloadItems();
            if (failed > 0) {
                Toast.makeText(requireContext(), getString(
                        R.string.vault_import_failed_fmt, imported.size(), failed),
                        Toast.LENGTH_LONG).show();
            } else {
                Toast.makeText(requireContext(),
                        getString(R.string.vault_import_done_fmt, imported.size()),
                        Toast.LENGTH_SHORT).show();
            }
            promptDeleteOriginals(imported);
        });
    }

    private void promptDeleteOriginals(List<VaultItem> imported) {
        List<String> sources = new ArrayList<>();
        for (VaultItem item : imported) {
            if (!item.sourceUri.isEmpty()) sources.add(item.sourceUri);
        }
        List<Uri> galleryUris = VaultSystemMediaDeleter.resolveGalleryUris(
                requireContext(), sources);
        if (galleryUris.isEmpty()) {
            return;
        }
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.vault_delete_source_title)
                .setMessage(R.string.vault_delete_source_msg)
                .setNegativeButton(R.string.vault_keep_originals, null)
                .setPositiveButton(R.string.vault_delete_source_confirm, (dialog, which) -> {
                    pendingGalleryUris = galleryUris;
                    if (VaultSystemMediaDeleter.hasPermissions(requireContext())) {
                        performOriginalDelete();
                    } else {
                        container.vaultSession.beginSystemFlow();
                        permissionLauncher.launch(VaultSystemMediaDeleter.requiredPermissions());
                    }
                })
                .show();
    }

    private void performOriginalDelete() {
        if (pendingGalleryUris.isEmpty()) return;
        IntentSender sender = VaultSystemMediaDeleter.requestDelete(
                requireContext(), pendingGalleryUris);
        pendingGalleryUris = new ArrayList<>();
        if (sender == null) {
            Toast.makeText(requireContext(), R.string.vault_delete_source_none,
                    Toast.LENGTH_SHORT).show();
            return;
        }
        container.vaultSession.beginSystemFlow();
        deleteOriginalsLauncher.launch(new IntentSenderRequest.Builder(sender).build());
    }

    // ------------------------------------------------------------------ export

    private void startExportSelection() {
        List<VaultItem> selected = itemAdapter.selectedItems();
        List<VaultItem> exportable = new ArrayList<>();
        for (VaultItem item : selected) {
            if (!item.isBurnAfterView()) exportable.add(item);
        }
        if (exportable.isEmpty()) {
            if (!selected.isEmpty()) {
                Toast.makeText(requireContext(), R.string.vault_burn_no_export,
                        Toast.LENGTH_SHORT).show();
            }
            return;
        }
        exportQueue.clear();
        exportQueue.addAll(exportable);
        startNextExport();
    }

    private void startNextExport() {
        if (exportQueue.isEmpty()) return;
        VaultItem item = exportQueue.poll();
        if (item == null) return;
        exportingItem = item;
        container.vaultSession.beginSystemFlow();
        exportLauncher.launch(repository.exportFileName(item));
    }

    private void confirmDeleteSelection() {
        List<VaultItem> selected = itemAdapter.selectedItems();
        if (selected.isEmpty()) return;
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.vault_delete)
                .setMessage(getString(R.string.vault_delete_confirm, selected.size()))
                .setNegativeButton(R.string.vault_cancel, null)
                .setPositiveButton(R.string.vault_delete, (dialog, which) -> {
                    setBusy(true);
                    repository.deleteItems(selected, () -> {
                        if (binding == null) return;
                        setBusy(false);
                        itemAdapter.setSelectionMode(false);
                        reloadItems();
                        Toast.makeText(requireContext(), R.string.vault_deleted,
                                Toast.LENGTH_SHORT).show();
                    });
                })
                .show();
    }

    private void setBusy(boolean busy) {
        if (binding == null) return;
        binding.pbVaultProgress.setVisibility(busy ? View.VISIBLE : View.GONE);
        binding.btnVaultImport.setEnabled(!busy);
        binding.btnVaultCamera.setEnabled(!busy);
    }

    @Override
    public void onDestroyView() {
        albumAuthorized = false;
        passwordPromptShown = false;
        if (isAdded() && container != null
                && !container.entitlementManager.isScreenShieldEnabled()
                && !container.appLockManager.isEnabled()) {
            requireActivity().getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
        }
        binding = null;
        super.onDestroyView();
    }
}
