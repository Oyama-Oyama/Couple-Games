package com.velvet.couplesgame.core.vault;

import android.Manifest;
import android.app.RecoverableSecurityException;
import android.content.ContentResolver;
import android.content.Context;
import android.content.IntentSender;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.provider.MediaStore;
import androidx.core.content.ContextCompat;
import java.util.ArrayList;
import java.util.List;

/**
 * Asks the system to permanently delete the gallery originals after a successful import.
 *
 * <p>On Android 11+ {@link MediaStore#createDeleteRequest} shows the system consent dialog
 * and deletes the media permanently, so nothing is left behind in the "Recently deleted"
 * album. Older versions fall back to a direct delete / the recoverable-security prompt.
 */
public final class VaultSystemMediaDeleter {

    private VaultSystemMediaDeleter() {
    }

    public static String[] requiredPermissions() {
        if (Build.VERSION.SDK_INT >= 33) {
            return new String[]{Manifest.permission.READ_MEDIA_IMAGES,
                    Manifest.permission.READ_MEDIA_VIDEO};
        }
        if (Build.VERSION.SDK_INT >= 29) {
            return new String[]{Manifest.permission.READ_EXTERNAL_STORAGE};
        }
        return new String[]{Manifest.permission.READ_EXTERNAL_STORAGE,
                Manifest.permission.WRITE_EXTERNAL_STORAGE};
    }

    public static boolean hasPermissions(Context context) {
        for (String permission : requiredPermissions()) {
            if (ContextCompat.checkSelfPermission(context, permission)
                    != PackageManager.PERMISSION_GRANTED) {
                return false;
            }
        }
        return true;
    }

    /** Maps picked document URIs to gallery URIs when the picker returned MediaStore docs. */
    public static List<Uri> resolveGalleryUris(Context context, List<String> sourceUris) {
        List<Uri> resolved = new ArrayList<>();
        if (sourceUris == null) return resolved;
        for (String raw : sourceUris) {
            if (raw == null || raw.isEmpty()) continue;
            Uri uri = Uri.parse(raw);
            if (Build.VERSION.SDK_INT >= 29) {
                try {
                    Uri mediaUri = MediaStore.getMediaUri(context, uri);
                    if (mediaUri != null) {
                        resolved.add(mediaUri);
                        continue;
                    }
                } catch (Exception ignored) {
                }
            }
            if ("media".equals(uri.getAuthority())) resolved.add(uri);
        }
        return resolved;
    }

    /**
     * Returns a system-confirmation {@link IntentSender} for the permanent delete, or
     * {@code null} when the platform deleted directly / cannot help.
     */
    public static IntentSender requestDelete(Context context, List<Uri> uris) {
        if (uris == null || uris.isEmpty()) return null;
        ContentResolver resolver = context.getContentResolver();
        if (Build.VERSION.SDK_INT >= 30) {
            try {
                return MediaStore.createDeleteRequest(resolver, uris).getIntentSender();
            } catch (Exception e) {
                return null;
            }
        }
        for (Uri uri : uris) {
            try {
                resolver.delete(uri, null, null);
            } catch (RecoverableSecurityException e) {
                return e.getUserAction().getActionIntent().getIntentSender();
            } catch (Exception ignored) {
            }
        }
        return null;
    }
}
