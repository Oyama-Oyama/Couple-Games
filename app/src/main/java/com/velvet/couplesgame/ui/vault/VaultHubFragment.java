package com.velvet.couplesgame.ui.vault;

import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Toast;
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
import com.velvet.couplesgame.core.vault.VaultRepository;
import com.velvet.couplesgame.databinding.DialogVaultAlbumBinding;
import com.velvet.couplesgame.databinding.FragmentVaultHubBinding;
import com.velvet.couplesgame.ui.common.HapticHelper;

/** Home of the private vault: encrypted sub-albums and album management. */
public class VaultHubFragment extends Fragment {

    private FragmentVaultHubBinding binding;
    private AppContainer container;
    private VaultRepository repository;
    private VaultAlbumAdapter albumAdapter;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup parent,
                             @Nullable Bundle savedInstanceState) {
        binding = FragmentVaultHubBinding.inflate(inflater, parent, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);
        container = ((CouplesGameApp) requireActivity().getApplication()).getContainer();
        repository = container.vaultRepository;

        albumAdapter = new VaultAlbumAdapter(new VaultAlbumAdapter.Listener() {
            @Override
            public void onAlbumClick(VaultAlbum album) {
                HapticHelper.tick(binding.getRoot());
                openAlbum(album);
            }

            @Override
            public void onAlbumLongClick(VaultAlbum album) {
                HapticHelper.tick(binding.getRoot());
                showAlbumOptions(album);
            }
        });
        binding.rvVaultAlbums.setLayoutManager(new GridLayoutManager(requireContext(), 2));
        binding.rvVaultAlbums.setAdapter(albumAdapter);

        binding.btnVaultCreate.setOnClickListener(v -> {
            HapticHelper.tick(v);
            showCreateAlbumDialog();
        });

        repository.ensureSeeded(this::reloadAlbums);
    }

    @Override
    public void onResume() {
        super.onResume();
        if (repository != null) reloadAlbums();
    }

    private void reloadAlbums() {
        if (binding == null) return;
        repository.loadAlbums(albums -> {
            if (binding == null) return;
            albumAdapter.submit(albums);
        });
    }

    private void openAlbum(VaultAlbum album) {
        if (album.hasPassword && !repository.session().isUnlocked(album.id)) {
            VaultDialogs.promptPassword(this,
                    getString(R.string.vault_album_password_title), "",
                    password -> repository.verifyAlbumPassword(album.id, password, ok -> {
                        if (!isAdded()) return;
                        if (Boolean.TRUE.equals(ok)) {
                            navigateToAlbum(album.id);
                        } else {
                            Toast.makeText(requireContext(),
                                    R.string.vault_album_password_wrong, Toast.LENGTH_SHORT).show();
                        }
                    }), null);
            return;
        }
        navigateToAlbum(album.id);
    }

    private void navigateToAlbum(long albumId) {
        if (binding == null) return;
        Bundle args = new Bundle();
        args.putLong(VaultAlbumFragment.ARG_ALBUM_ID, albumId);
        Navigation.findNavController(binding.getRoot())
                .navigate(R.id.action_vault_to_album, args);
    }

    private void showCreateAlbumDialog() {
        DialogVaultAlbumBinding dialogBinding = DialogVaultAlbumBinding.inflate(
                LayoutInflater.from(requireContext()));
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.vault_new_album_title)
                .setView(dialogBinding.getRoot())
                .setNegativeButton(R.string.vault_cancel, null)
                .setPositiveButton(R.string.vault_create, (dialog, which) -> {
                    String name = dialogBinding.etAlbumName.getText() == null ? ""
                            : dialogBinding.etAlbumName.getText().toString().trim();
                    String password = dialogBinding.etAlbumPassword.getText() == null ? ""
                            : dialogBinding.etAlbumPassword.getText().toString();
                    if (name.isEmpty()) {
                        Toast.makeText(requireContext(), R.string.vault_album_name_hint,
                                Toast.LENGTH_SHORT).show();
                        return;
                    }
                    repository.createAlbum(name, password, id -> {
                        if (!isAdded()) return;
                        HapticHelper.confirm(binding.getRoot());
                        reloadAlbums();
                    });
                })
                .show();
    }

    private void showAlbumOptions(VaultAlbum album) {
        if (album.hasPassword && !repository.session().isUnlocked(album.id)) {
            VaultDialogs.promptPassword(this,
                    getString(R.string.vault_album_password_title), "",
                    password -> repository.verifyAlbumPassword(album.id, password, ok -> {
                        if (!isAdded()) return;
                        if (Boolean.TRUE.equals(ok)) {
                            showAlbumOptionsUnlocked(album);
                        } else {
                            Toast.makeText(requireContext(),
                                    R.string.vault_album_password_wrong, Toast.LENGTH_SHORT).show();
                        }
                    }), null);
            return;
        }
        showAlbumOptionsUnlocked(album);
    }

    private void showAlbumOptionsUnlocked(VaultAlbum album) {
        CharSequence[] options = new CharSequence[]{
                getString(R.string.vault_album_password_set),
                getString(R.string.vault_album_delete)
        };
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(album.name)
                .setItems(options, (dialog, which) -> {
                    if (which == 0) {
                        VaultDialogs.promptPassword(this,
                                getString(R.string.vault_album_password_set),
                                getString(R.string.vault_album_password_clear_hint), true, password ->
                                        repository.updateAlbumPassword(album.id, password, ok -> {
                                            if (!isAdded()) return;
                                            if (!Boolean.TRUE.equals(ok)) {
                                                Toast.makeText(requireContext(),
                                                        R.string.vault_album_password_wrong,
                                                        Toast.LENGTH_SHORT).show();
                                                return;
                                            }
                                            Toast.makeText(requireContext(),
                                                    R.string.vault_album_password_saved,
                                                    Toast.LENGTH_SHORT).show();
                                            reloadAlbums();
                                        }), null);
                    } else {
                        confirmDeleteAlbum(album);
                    }
                })
                .show();
    }

    private void confirmDeleteAlbum(VaultAlbum album) {
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle(R.string.vault_album_delete)
                .setMessage(R.string.vault_album_delete_confirm)
                .setNegativeButton(R.string.vault_cancel, null)
                .setPositiveButton(R.string.vault_album_delete, (dialog, which) ->
                        repository.deleteAlbum(album.id, deleted -> {
                            if (!isAdded()) return;
                            if (!Boolean.TRUE.equals(deleted)) {
                                Toast.makeText(requireContext(),
                                        R.string.vault_album_password_wrong,
                                        Toast.LENGTH_SHORT).show();
                                return;
                            }
                            Toast.makeText(requireContext(), R.string.vault_album_deleted,
                                    Toast.LENGTH_SHORT).show();
                            reloadAlbums();
                        }))
                .show();
    }

    @Override
    public void onDestroyView() {
        super.onDestroyView();
        binding = null;
    }
}
