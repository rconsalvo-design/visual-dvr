import { useState, useCallback } from 'react';
import { Upload, Image, X, FileText } from 'lucide-react';
import { useMapStore } from '../../store/mapStore';

interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (canvasId: string) => void;
}

export function UploadModal({ isOpen, onClose, onSuccess }: UploadModalProps) {
  const { createCanvas, isLoading } = useMapStore();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [isPdf, setIsPdf] = useState(false);
  const [pdfPage, setPdfPage] = useState(0);
  const [pdfDpi, setPdfDpi] = useState(200);

  const handleFileSelect = useCallback((selectedFile: File) => {
    const isImage = selectedFile.type.startsWith('image/');
    const isPdfFile = selectedFile.type === 'application/pdf';

    if (isImage || isPdfFile) {
      setFile(selectedFile);
      setIsPdf(isPdfFile);

      if (isImage) {
        const reader = new FileReader();
        reader.onload = (e) => setPreview(e.target?.result as string);
        reader.readAsDataURL(selectedFile);
      } else {
        // PDF preview placeholder
        setPreview(null);
      }
    }
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const droppedFile = e.dataTransfer.files[0];
      if (droppedFile) handleFileSelect(droppedFile);
    },
    [handleFileSelect]
  );

  const handleSubmit = async () => {
    if (!name || !file) return;

    try {
      const canvas = await createCanvas(name, description || null, file, pdfPage, pdfDpi);
      onSuccess(canvas.id);
      onClose();
      // Reset form
      setName('');
      setDescription('');
      setFile(null);
      setPreview(null);
      setIsPdf(false);
      setPdfPage(0);
      setPdfDpi(200);
    } catch (err) {
      console.error('Upload failed:', err);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-lg max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-200 sticky top-0 bg-white">
          <h2 className="text-lg font-semibold text-gray-900">
            Carica Planimetria
          </h2>
          <button
            onClick={onClose}
            className="p-2 text-gray-500 hover:text-gray-700 rounded-lg hover:bg-gray-100"
          >
            <X size={20} />
          </button>
        </div>

        {/* Content */}
        <div className="p-4 space-y-4">
          {/* Name input */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Nome *
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Es: Reparto Produzione"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          {/* Description input */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Descrizione
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Descrizione opzionale..."
              rows={2}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
            />
          </div>

          {/* File upload area */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              File Planimetria *
            </label>
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleDrop}
              className={`
                relative border-2 border-dashed rounded-lg p-6 text-center cursor-pointer
                transition-colors duration-200
                ${dragOver ? 'border-blue-500 bg-blue-50' : 'border-gray-300 hover:border-gray-400'}
              `}
              onClick={() => document.getElementById('file-input')?.click()}
            >
              <input
                id="file-input"
                type="file"
                accept="image/jpeg,image/png,application/pdf"
                onChange={(e) => {
                  const selectedFile = e.target.files?.[0];
                  if (selectedFile) handleFileSelect(selectedFile);
                }}
                className="hidden"
              />

              {file ? (
                <div className="space-y-3">
                  {preview ? (
                    <img
                      src={preview}
                      alt="Preview"
                      className="max-h-40 mx-auto rounded-lg shadow-sm"
                    />
                  ) : (
                    <div className="w-16 h-16 mx-auto bg-red-100 rounded-lg flex items-center justify-center">
                      <FileText size={32} className="text-red-500" />
                    </div>
                  )}
                  <p className="text-sm text-gray-600">{file.name}</p>
                  {isPdf && (
                    <span className="inline-block px-2 py-1 text-xs bg-red-100 text-red-700 rounded">
                      PDF - verrà convertito in immagine
                    </span>
                  )}
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setFile(null);
                      setPreview(null);
                      setIsPdf(false);
                    }}
                    className="text-sm text-red-600 hover:text-red-800"
                  >
                    Rimuovi
                  </button>
                </div>
              ) : (
                <div className="space-y-2">
                  <div className="w-12 h-12 mx-auto bg-gray-100 rounded-full flex items-center justify-center">
                    <Image size={24} className="text-gray-400" />
                  </div>
                  <p className="text-sm text-gray-600">
                    Trascina un file o{' '}
                    <span className="text-blue-600 font-medium">sfoglia</span>
                  </p>
                  <p className="text-xs text-gray-500">JPG, PNG o PDF, max 50MB</p>
                </div>
              )}
            </div>
          </div>

          {/* PDF Options */}
          {isPdf && (
            <div className="bg-gray-50 rounded-lg p-4 space-y-3">
              <h4 className="text-sm font-medium text-gray-700">Opzioni PDF</h4>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-gray-600 mb-1">
                    Numero Pagina
                  </label>
                  <input
                    type="number"
                    min="1"
                    value={pdfPage + 1}
                    onChange={(e) => setPdfPage(Math.max(0, parseInt(e.target.value) - 1))}
                    className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-600 mb-1">
                    Risoluzione (DPI)
                  </label>
                  <select
                    value={pdfDpi}
                    onChange={(e) => setPdfDpi(parseInt(e.target.value))}
                    className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value={100}>100 DPI (Bassa)</option>
                    <option value={150}>150 DPI (Media)</option>
                    <option value={200}>200 DPI (Alta)</option>
                    <option value={300}>300 DPI (Molto Alta)</option>
                  </select>
                </div>
              </div>
              <p className="text-xs text-gray-500">
                Risoluzioni alte producono immagini più dettagliate ma più pesanti
              </p>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex gap-3 p-4 border-t border-gray-200 sticky bottom-0 bg-white">
          <button
            onClick={onClose}
            className="flex-1 px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
          >
            Annulla
          </button>
          <button
            onClick={handleSubmit}
            disabled={!name || !file || isLoading}
            className="flex-1 px-4 py-2 text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            {isLoading ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                <span>Caricamento...</span>
              </>
            ) : (
              <>
                <Upload size={18} />
                <span>Carica</span>
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
