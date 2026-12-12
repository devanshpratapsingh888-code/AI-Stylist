import React, { useRef } from 'react';
import { Upload, Camera, X } from 'lucide-react';

/**
 * Shared UploadZone supporting click-to-browse, drag & drop, mobile camera capture,
 * and preview with clear/replace actions.
 */
export default function UploadZone({
  previewUrl,
  onFileSelect,
  onClear,
  title = 'Upload a photo',
  subtitle = 'Drag and drop, click to browse, or paste (Ctrl+V)',
  hint = 'Supports JPG, PNG, WebP',
  previewAlt = 'Uploaded photo preview',
  accept = 'image/jpeg,image/png,image/webp',
  compact = false,
  error = null,
}) {
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      onFileSelect?.(file);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (file && file.type.startsWith('image/')) {
      onFileSelect?.(file);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      fileInputRef.current?.click();
    }
  };

  return (
    <div className="space-y-3">
      <div
        role="button"
        tabIndex={0}
        aria-label={previewUrl ? 'Replace uploaded photo' : title}
        onDragOver={(e) => e.preventDefault()}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        onKeyDown={handleKeyDown}
        className={`relative rounded-[14px] border-2 border-dashed transition-colors cursor-pointer ${
          previewUrl
            ? 'border-primary/40 bg-surface p-4'
            : `border-border hover:border-primary/50 bg-canvas ${
                compact ? 'p-4' : 'p-6 sm:p-8'
              }`
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept={accept}
          className="hidden"
          onChange={handleFileChange}
        />
        <input
          ref={cameraInputRef}
          type="file"
          accept="image/*"
          capture="environment"
          className="hidden"
          onChange={handleFileChange}
        />

        {previewUrl ? (
          <div className="flex items-center gap-4">
            <div className="w-20 h-24 sm:w-24 sm:h-28 rounded-[8px] overflow-hidden bg-surface-muted border border-border shrink-0">
              <img
                src={previewUrl}
                alt={previewAlt}
                className="w-full h-full object-cover"
              />
            </div>
            <div className="flex-1 min-w-0 space-y-2">
              <p className="text-sm font-medium text-ink">Photo ready</p>
              <p className="text-xs text-ink-muted">Click here to choose a different photo.</p>
              {onClear && (
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    if (fileInputRef.current) fileInputRef.current.value = '';
                    if (cameraInputRef.current) cameraInputRef.current.value = '';
                    onClear();
                  }}
                  className="inline-flex items-center gap-1.5 min-h-[44px] px-3 py-2 rounded-[8px] border border-border bg-surface text-xs font-medium text-ink hover:bg-surface-muted transition-colors"
                >
                  <X className="w-3.5 h-3.5" />
                  <span>Remove photo</span>
                </button>
              )}
            </div>
          </div>
        ) : (
          <div className={`text-center ${compact ? 'space-y-1.5' : 'space-y-3'}`}>
            <div
              className={`${
                compact ? 'w-10 h-10' : 'w-12 h-12'
              } rounded-[14px] bg-surface border border-border text-primary flex items-center justify-center mx-auto`}
            >
              <Upload className={compact ? 'w-4 h-4' : 'w-5 h-5'} />
            </div>
            <div className="space-y-0.5">
              <p className="text-sm font-medium text-ink">{title}</p>
              <p className="text-xs text-ink-muted">{subtitle}</p>
            </div>
            <p className="text-xs text-ink-muted">{hint}</p>
          </div>
        )}
      </div>

      {/* Mobile camera action */}
      {!previewUrl && (
        <div className="sm:hidden">
          <button
            type="button"
            onClick={() => cameraInputRef.current?.click()}
            className="btn-secondary w-full"
          >
            <Camera className="w-4 h-4" />
            <span>Take a photo with camera</span>
          </button>
        </div>
      )}

      {error && (
        <p className="text-xs text-danger" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
