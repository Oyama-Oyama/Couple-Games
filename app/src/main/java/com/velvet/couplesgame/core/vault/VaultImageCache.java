package com.velvet.couplesgame.core.vault;

import android.graphics.Bitmap;
import android.util.LruCache;

/**
 * Thumbnail cache that lives only in memory.
 *
 * <p>Decrypted thumbnails are never written to a cache directory, so no plaintext
 * {@code .jpg} can survive on disk, and the cache is cleared whenever the vault locks.
 */
public final class VaultImageCache {

    private static final int MAX_BYTES = 32 * 1024 * 1024;
    private static final LruCache<String, Bitmap> CACHE = new LruCache<String, Bitmap>(MAX_BYTES) {
        @Override
        protected int sizeOf(String key, Bitmap value) {
            return value.getByteCount();
        }
    };

    private VaultImageCache() {
    }

    public static Bitmap get(String key) {
        if (key == null || key.isEmpty()) return null;
        return CACHE.get(key);
    }

    public static void put(String key, Bitmap bitmap) {
        if (key == null || key.isEmpty() || bitmap == null) return;
        CACHE.put(key, bitmap);
    }

    public static void clear() {
        CACHE.evictAll();
    }
}
