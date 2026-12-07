package com.velvet.couplesgame.ui.vault;

import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.vault.VaultItem;
import com.velvet.couplesgame.core.vault.VaultRepository;
import com.velvet.couplesgame.databinding.ItemVaultMediaBinding;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * Grid of encrypted items. Thumbnails are decrypted in memory through the repository and
 * never read from a plaintext cache file.
 */
public class VaultItemAdapter extends RecyclerView.Adapter<VaultItemAdapter.Holder> {

    public interface Listener {
        void onItemClick(VaultItem item);

        void onItemLongClick(VaultItem item);
    }

    private final VaultRepository repository;
    private final Listener listener;
    private final List<VaultItem> items = new ArrayList<>();
    private final Set<Long> selectedIds = new LinkedHashSet<>();
    private boolean selectionMode;

    public VaultItemAdapter(VaultRepository repository, Listener listener) {
        this.repository = repository;
        this.listener = listener;
    }

    public void submit(List<VaultItem> values) {
        items.clear();
        if (values != null) items.addAll(values);
        selectedIds.retainAll(idsOf(items));
        if (selectedIds.isEmpty()) selectionMode = false;
        notifyDataSetChanged();
    }

    public boolean isSelectionMode() {
        return selectionMode;
    }

    public void setSelectionMode(boolean enabled) {
        if (selectionMode == enabled) return;
        selectionMode = enabled;
        if (!enabled) selectedIds.clear();
        notifyDataSetChanged();
    }

    public void toggleSelection(VaultItem item) {
        if (item == null) return;
        selectionMode = true;
        if (!selectedIds.remove(item.id)) selectedIds.add(item.id);
        notifyDataSetChanged();
    }

    public int selectedCount() {
        return selectedIds.size();
    }

    public List<VaultItem> selectedItems() {
        List<VaultItem> result = new ArrayList<>();
        for (VaultItem item : items) {
            if (selectedIds.contains(item.id)) result.add(item);
        }
        return result;
    }

    private static Set<Long> idsOf(List<VaultItem> source) {
        Set<Long> ids = new LinkedHashSet<>();
        for (VaultItem item : source) ids.add(item.id);
        return ids;
    }

    @NonNull
    @Override
    public Holder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        ItemVaultMediaBinding binding = ItemVaultMediaBinding.inflate(
                LayoutInflater.from(parent.getContext()), parent, false);
        return new Holder(binding);
    }

    @Override
    public void onBindViewHolder(@NonNull Holder holder, int position) {
        VaultItem item = items.get(position);
        holder.boundItem = item;
        holder.binding.ivVaultThumb.setImageDrawable(null);
        holder.binding.tvVaultMediaBadge.setVisibility(View.GONE);
        holder.binding.ivVaultThumb.setVisibility(View.VISIBLE);

        if (item.isBurnAfterView()) {
            // No thumbnail is stored for burn items, so nothing can be revealed in the grid.
            holder.binding.ivVaultThumb.setVisibility(View.INVISIBLE);
            holder.binding.tvVaultMediaBadge.setVisibility(View.VISIBLE);
            holder.binding.tvVaultMediaBadge.setText(item.burnMode == VaultItem.BURN_TIMED
                    ? holder.itemView.getContext().getString(
                    R.string.vault_timed_badge_fmt, Math.max(1, item.burnSeconds))
                    : holder.itemView.getContext().getString(R.string.vault_burn_badge));
        } else if (item.isVideo()) {
            holder.binding.tvVaultMediaBadge.setVisibility(View.VISIBLE);
            holder.binding.tvVaultMediaBadge.setText(R.string.vault_video_badge);
        }

        repository.loadThumb(item, bitmap -> {
            if (holder.boundItem != item || bitmap == null) return;
            holder.binding.ivVaultThumb.setImageBitmap(bitmap);
        });

        boolean selected = selectedIds.contains(item.id);
        holder.binding.viewVaultSelected.setVisibility(selected ? View.VISIBLE : View.GONE);
        holder.binding.tvVaultSelectedMark.setVisibility(selected ? View.VISIBLE : View.GONE);

        holder.binding.getRoot().setOnClickListener(v -> {
            if (selectionMode) listener.onItemLongClick(item);
            else listener.onItemClick(item);
        });
        holder.binding.getRoot().setOnLongClickListener(v -> {
            listener.onItemLongClick(item);
            return true;
        });
    }

    @Override
    public int getItemCount() {
        return items.size();
    }

    static final class Holder extends RecyclerView.ViewHolder {
        final ItemVaultMediaBinding binding;
        VaultItem boundItem;

        Holder(ItemVaultMediaBinding binding) {
            super(binding.getRoot());
            this.binding = binding;
        }
    }
}
