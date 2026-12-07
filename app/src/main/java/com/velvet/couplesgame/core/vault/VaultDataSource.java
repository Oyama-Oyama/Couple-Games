package com.velvet.couplesgame.core.vault;

import android.net.Uri;
import androidx.annotation.Nullable;
import androidx.media3.common.C;
import androidx.media3.common.PlaybackException;
import androidx.media3.datasource.BaseDataSource;
import androidx.media3.datasource.DataSource;
import androidx.media3.datasource.DataSpec;
import androidx.media3.datasource.DataSourceException;
import java.io.IOException;
import java.io.RandomAccessFile;
import javax.crypto.SecretKey;

/**
 * ExoPlayer data source that decrypts a vault container on demand.
 *
 * <p>ExoPlayer asks for a byte range, this source maps it to a chunk index, decrypts only
 * that chunk in memory and hands the bytes back. Seeking works the same way, so a large
 * private video starts playing almost instantly and never produces a plaintext file or a
 * plaintext HTTP proxy.
 */
public final class VaultDataSource extends BaseDataSource {

    public static final String SCHEME = "vault";

    public static final class Factory implements DataSource.Factory {
        private final String path;
        private final Uri uri;
        private final SecretKey key;

        public Factory(String path, Uri uri, SecretKey key) {
            this.path = path;
            this.uri = uri;
            this.key = key;
        }

        @Override
        public DataSource createDataSource() {
            return new VaultDataSource(path, uri, key);
        }
    }

    public static Factory factory(VaultItem item, SecretKey key) {
        return new Factory(item.path, Uri.parse(SCHEME + "://item/" + item.id), key);
    }

    private final String path;
    private final Uri uri;
    private final SecretKey key;

    @Nullable
    private RandomAccessFile file;
    @Nullable
    private VaultCrypto.Header header;
    @Nullable
    private byte[] chunk;
    private long chunkIndex = -1;
    private long position;
    private boolean opened;

    private VaultDataSource(String path, Uri uri, SecretKey key) {
        super(false);
        this.path = path;
        this.uri = uri;
        this.key = key;
    }

    @Override
    public long open(DataSpec dataSpec) throws IOException {
        transferInitializing(dataSpec);
        try {
            file = new RandomAccessFile(path, "r");
            header = VaultCrypto.readHeader(file);
        } catch (IOException e) {
            closeQuietly();
            throw new DataSourceException(e, PlaybackException.ERROR_CODE_IO_UNSPECIFIED);
        }
        if (dataSpec.position > header.plainSize) {
            closeQuietly();
            throw new DataSourceException(DataSourceException.POSITION_OUT_OF_RANGE);
        }
        position = dataSpec.position;
        chunkIndex = -1;
        chunk = null;
        opened = true;
        transferStarted(dataSpec);
        return header.plainSize - position;
    }

    @Override
    public int read(byte[] buffer, int offset, int length) throws IOException {
        if (length == 0) return 0;
        if (file == null || header == null) return C.RESULT_END_OF_INPUT;
        if (position >= header.plainSize) return C.RESULT_END_OF_INPUT;

        long index = position / header.chunkSize;
        int within = (int) (position % header.chunkSize);
        if (index != chunkIndex) {
            try {
                chunk = VaultCrypto.readChunk(file, header, key, index);
            } catch (IOException e) {
                throw new DataSourceException(e,
                        PlaybackException.ERROR_CODE_IO_UNSPECIFIED);
            }
            chunkIndex = index;
        }
        if (chunk == null || within >= chunk.length) return C.RESULT_END_OF_INPUT;

        int available = chunk.length - within;
        int toRead = Math.min(length, available);
        System.arraycopy(chunk, within, buffer, offset, toRead);
        position += toRead;
        bytesTransferred(toRead);
        return toRead;
    }

    @Nullable
    @Override
    public Uri getUri() {
        return uri;
    }

    @Override
    public void close() throws IOException {
        if (opened) {
            opened = false;
            transferEnded();
        }
        chunk = null;
        header = null;
        chunkIndex = -1;
        closeQuietly();
    }

    private void closeQuietly() {
        if (file != null) {
            try {
                file.close();
            } catch (IOException ignored) {
            }
            file = null;
        }
    }
}
