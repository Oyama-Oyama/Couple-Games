package com.velvet.couplesgame.ui.vault;

import android.view.LayoutInflater;
import android.view.ViewGroup;
import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.vault.VaultAlbum;
import com.velvet.couplesgame.databinding.ItemVaultAlbumBinding;
import java.util.ArrayList;
import java.util.List;

/** Grid of private sub-albums. */
public class VaultAlbumAdapter extends RecyclerView.Adapter<VaultAlbumAdapter.Holder> {

    public interface Listener {
        void onAlbumClick(VaultAlbum album);

        void onAlbumLongClick(VaultAlbum album);
    }

    private final List<VaultAlbum> albums = new ArrayList<>();
    private final Listener listener;

    public VaultAlbumAdapter(Listener listener) {
        this.listener = listener;
    }

    public void submit(List<VaultAlbum> values) {
        albums.clear();
        if (values != null) albums.addAll(values);
        notifyDataSetChanged();
    }

    @NonNull
    @Override
    public Holder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        ItemVaultAlbumBinding binding = ItemVaultAlbumBinding.inflate(
                LayoutInflater.from(parent.getContext()), parent, false);
        return new Holder(binding);
    }

    @Override
    public void onBindViewHolder(@NonNull Holder holder, int position) {
        VaultAlbum album = albums.get(position);
        holder.binding.tvAlbumName.setText(album.name);
        holder.binding.tvAlbumMeta.setText(holder.itemView.getContext()
                .getString(R.string.vault_album_meta_fmt, album.itemCount));
        holder.binding.tvAlbumLock.setVisibility(album.hasPassword
                ? android.view.View.VISIBLE : android.view.View.GONE);
        holder.binding.getRoot().setOnClickListener(v -> listener.onAlbumClick(album));
        holder.binding.getRoot().setOnLongClickListener(v -> {
            listener.onAlbumLongClick(album);
            return true;
        });
    }

    @Override
    public int getItemCount() {
        return albums.size();
    }

    static final class Holder extends RecyclerView.ViewHolder {
        final ItemVaultAlbumBinding binding;

        Holder(ItemVaultAlbumBinding binding) {
            super(binding.getRoot());
            this.binding = binding;
        }
    }
}
