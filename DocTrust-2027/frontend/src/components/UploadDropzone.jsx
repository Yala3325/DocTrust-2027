import React, { useRef, useState } from "react";
import {
  UploadCloud,
  FileText,
  FileImage,
  X,
  AlertCircle,
  CheckCircle2,
} from "lucide-react";

const ALLOWED_EXTENSIONS = [".pdf", ".jpg", ".jpeg", ".png", ".txt"];
const MAX_SIZE_BYTES = 10 * 1024 * 1024;

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function UploadDropzone({
  selectedFile,
  onSelectFile,
  onClearFile,
  disabled = false,
  uploadProgress = 0,
  isUploading = false,
}) {
  const inputRef = useRef(null);
  const [dragActive, setDragActive] = useState(false);
  const [validationError, setValidationError] = useState("");

  const validateAndPick = (file) => {
    setValidationError("");
    if (!file) return;

    const ext = `.${(file.name.split(".").pop() || "").toLowerCase()}`;
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
      setValidationError(
        `Unsupported file format (${ext}). Please select PDF, JPG, JPEG, PNG, or TXT.`
      );
      return;
    }

    if (file.size === 0) {
      setValidationError("Selected file is empty (0 bytes).");
      return;
    }

    if (file.size > MAX_SIZE_BYTES) {
      setValidationError("File exceeds the maximum 10 MB limit.");
      return;
    }

    onSelectFile(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (disabled) return;
    if (e.dataTransfer?.files?.[0]) {
      validateAndPick(e.dataTransfer.files[0]);
    }
  };

  const extLabel = selectedFile
    ? (selectedFile.name.split(".").pop() || "FILE").toUpperCase()
    : "";
  const isImage = ["JPG", "JPEG", "PNG"].includes(extLabel);

  return (
    <div className="space-y-4">
      <div
        onDragEnter={(e) => {
          e.preventDefault();
          if (!disabled) setDragActive(true);
        }}
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setDragActive(true);
        }}
        onDragLeave={(e) => {
          e.preventDefault();
          setDragActive(false);
        }}
        onDrop={handleDrop}
        className={`relative rounded-2xl border-2 border-dashed p-8 sm:p-10 text-center transition-all ${
          dragActive
            ? "border-[#2563EB] bg-[#2563EB]/5"
            : "border-[#CBD5E1] bg-[#F4F7FC]/60 hover:border-[#4779EA] hover:bg-[#F4F7FC]"
        } ${disabled ? "opacity-60 pointer-events-none" : ""}`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.jpg,.jpeg,.png,.txt"
          className="hidden"
          disabled={disabled}
          onChange={(e) => {
            validateAndPick(e.target.files?.[0]);
            e.target.value = "";
          }}
        />

        <div className="w-14 h-14 mx-auto rounded-2xl bg-[#2563EB]/10 text-[#2563EB] flex items-center justify-center mb-4">
          <UploadCloud className="w-7 h-7" />
        </div>

        <h3 className="text-base font-bold text-[#172B4D]">
          Drag and drop your document here
        </h3>
        <p className="text-sm text-[#68768B] mt-1 mb-5">
          Supported formats: PDF, JPG, JPEG, PNG, TXT &middot; Max 10 MB
        </p>

        <button
          type="button"
          disabled={disabled}
          onClick={() => inputRef.current?.click()}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white border border-[#E5EAF2] hover:border-[#2563EB] text-sm font-semibold text-[#172B4D] shadow-xs transition-colors"
        >
          Browse Files
        </button>
      </div>

      {validationError && (
        <div className="flex items-start gap-2.5 rounded-xl bg-[#E64D5A]/10 border border-[#E64D5A]/25 px-4 py-3 text-sm text-[#E64D5A]">
          <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
          <span>{validationError}</span>
        </div>
      )}

      {selectedFile && (
        <div className="rounded-xl border border-[#E5EAF2] bg-white p-4 flex flex-col gap-3">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-3.5 min-w-0">
              <div className="w-10 h-10 rounded-xl bg-[#2563EB]/10 text-[#2563EB] flex items-center justify-center shrink-0">
                {isImage ? (
                  <FileImage className="w-5 h-5" />
                ) : (
                  <FileText className="w-5 h-5" />
                )}
              </div>
              <div className="min-w-0">
                <p className="text-sm font-semibold text-[#172B4D] truncate">
                  {selectedFile.name}
                </p>
                <div className="flex flex-wrap items-center gap-2 text-xs text-[#68768B] mt-0.5">
                  <span>{formatBytes(selectedFile.size)}</span>
                  <span>&middot;</span>
                  <span className="font-semibold text-[#2563EB]">
                    {extLabel}
                  </span>
                  <span>&middot;</span>
                  <span className="inline-flex items-center gap-1 text-[#16A36A] font-medium">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Validated
                  </span>
                </div>
              </div>
            </div>

            {!disabled && (
              <button
                type="button"
                onClick={onClearFile}
                className="p-2 rounded-lg text-[#68768B] hover:text-[#E64D5A] hover:bg-[#E64D5A]/10 transition-colors"
                aria-label="Remove selected file"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>

          {isUploading && (
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-xs font-medium text-[#68768B]">
                <span>Uploading &amp; extracting text</span>
                <span>{uploadProgress}%</span>
              </div>
              <div className="w-full h-2 rounded-full bg-[#E5EAF2] overflow-hidden">
                <div
                  className="h-full bg-[#2563EB] transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
