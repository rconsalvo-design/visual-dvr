import { useState, useEffect } from 'react';
import { useMapStore } from './store/mapStore';
import { FloorPlanMap } from './components/map/FloorPlanMap';
import { AssetsSidebar } from './components/sidebar/AssetsSidebar';
import { Toolbar } from './components/toolbar/Toolbar';
import { UploadModal } from './components/upload/UploadModal';
import { AlertsPanel } from './components/alerts/AlertsPanel';
import { AssetInspectorSidebar } from './components/inspector/AssetInspectorSidebar';
import { canvasApi } from './api/client';
import type { Canvas } from './types';
import { Plus, Map, Trash2 } from 'lucide-react';

function App() {
  const { canvas, loadCanvas, alerts, error, clearError, showAlerts, inspectorAssetId, closeInspector, checkProximity } = useMapStore();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [alertsPanelOpen, setAlertsPanelOpen] = useState(false);
  const [canvasList, setCanvasList] = useState<Canvas[]>([]);
  const [showCanvasList, setShowCanvasList] = useState(true);

  // Load canvas list on mount
  useEffect(() => {
    loadCanvasList();
  }, []);

  const loadCanvasList = async () => {
    try {
      const list = await canvasApi.list();
      setCanvasList(list);
      if (list.length === 0) {
        setShowCanvasList(true);
      }
    } catch (err) {
      console.error('Failed to load canvas list:', err);
    }
  };

  const handleSelectCanvas = async (id: string) => {
    await loadCanvas(id);
    setShowCanvasList(false);
  };

  const handleUploadSuccess = async (canvasId: string) => {
    await loadCanvasList();
    await loadCanvas(canvasId);
    setShowCanvasList(false);
  };

  const handleDeleteCanvas = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (confirm('Sei sicuro di voler eliminare questa planimetria?')) {
      try {
        await canvasApi.delete(id);
        await loadCanvasList();
        if (canvas?.id === id) {
          setShowCanvasList(true);
        }
      } catch (err) {
        console.error('Failed to delete canvas:', err);
      }
    }
  };

  // Show alerts panel when there are new alerts
  useEffect(() => {
    if (alerts.length > 0) {
      setAlertsPanelOpen(true);
    }
  }, [alerts.length]);

  // Clear error after 5 seconds
  useEffect(() => {
    if (error) {
      const timer = setTimeout(clearError, 5000);
      return () => clearTimeout(timer);
    }
  }, [error, clearError]);

  // Canvas selection screen
  if (showCanvasList || !canvas) {
    return (
      <div className="min-h-screen bg-gray-100">
        <header className="h-16 bg-white border-b border-gray-200 flex items-center px-6">
          <h1 className="text-xl font-semibold text-gray-900">
            Visual DVR - SafetyTwin
          </h1>
        </header>

        <div className="max-w-4xl mx-auto p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-medium text-gray-900">
              Le tue Planimetrie
            </h2>
            <button
              onClick={() => setUploadModalOpen(true)}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
            >
              <Plus size={18} />
              <span>Nuova Planimetria</span>
            </button>
          </div>

          {canvasList.length === 0 ? (
            <div className="bg-white rounded-xl p-12 text-center">
              <div className="w-16 h-16 mx-auto bg-gray-100 rounded-full flex items-center justify-center mb-4">
                <Map size={32} className="text-gray-400" />
              </div>
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                Nessuna planimetria
              </h3>
              <p className="text-gray-500 mb-6">
                Carica la tua prima planimetria per iniziare a mappare i rischi
              </p>
              <button
                onClick={() => setUploadModalOpen(true)}
                className="inline-flex items-center gap-2 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
              >
                <Plus size={18} />
                <span>Carica Planimetria</span>
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {canvasList.map((c) => (
                <div
                  key={c.id}
                  onClick={() => handleSelectCanvas(c.id)}
                  className="bg-white rounded-xl overflow-hidden shadow-sm hover:shadow-md transition-shadow cursor-pointer group"
                >
                  <div className="h-40 bg-gray-200 relative">
                    <img
                      src={`http://localhost:8000${c.image_path}`}
                      alt={c.name}
                      className="w-full h-full object-cover"
                    />
                    <button
                      onClick={(e) => handleDeleteCanvas(c.id, e)}
                      className="absolute top-2 right-2 p-2 bg-white rounded-lg shadow opacity-0 group-hover:opacity-100 transition-opacity hover:bg-red-50"
                    >
                      <Trash2 size={16} className="text-red-600" />
                    </button>
                  </div>
                  <div className="p-4">
                    <h3 className="font-medium text-gray-900">{c.name}</h3>
                    {c.description && (
                      <p className="text-sm text-gray-500 mt-1 truncate">
                        {c.description}
                      </p>
                    )}
                    <div className="flex items-center gap-4 mt-3 text-xs text-gray-500">
                      <span>{c.assets?.length || 0} asset</span>
                      {c.scale_px_per_meter && (
                        <span className="text-green-600">Calibrata</span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <UploadModal
          isOpen={uploadModalOpen}
          onClose={() => setUploadModalOpen(false)}
          onSuccess={handleUploadSuccess}
        />
      </div>
    );
  }

  // Main editor view
  return (
    <div className="h-screen flex flex-col overflow-hidden">
      <Toolbar
        onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
        sidebarOpen={sidebarOpen}
      />

      <div className="flex-1 flex overflow-hidden">
        {/* Sidebar - always visible on desktop, toggleable on mobile */}
        <div className={`hidden md:block ${sidebarOpen ? '' : 'md:hidden'}`}>
          <AssetsSidebar isOpen={true} onClose={() => setSidebarOpen(false)} />
        </div>

        {/* Mobile sidebar */}
        <div className="md:hidden">
          <AssetsSidebar
            isOpen={sidebarOpen}
            onClose={() => setSidebarOpen(false)}
          />
        </div>

        {/* Map */}
        <div className="flex-1 relative">
          <FloorPlanMap className="w-full h-full" />

          {/* Back button */}
          <button
            onClick={() => setShowCanvasList(true)}
            className="absolute top-4 left-4 z-10 px-4 py-2 bg-white rounded-lg shadow-md hover:shadow-lg flex items-center gap-2 text-gray-700"
          >
            <Map size={18} />
            <span className="hidden sm:inline">Cambia Planimetria</span>
          </button>
        </div>
      </div>

      {/* Alerts Panel */}
      <AlertsPanel
        isOpen={showAlerts && alertsPanelOpen}
        onClose={() => setAlertsPanelOpen(false)}
      />

      {/* Asset Inspector Sidebar */}
      <AssetInspectorSidebar
        assetId={inspectorAssetId}
        onClose={closeInspector}
        onAssetUpdated={() => {
          // Refresh proximity check after risk changes
          checkProximity();
        }}
      />

      {/* Error toast */}
      {error && (
        <div className="toast error">
          {error}
        </div>
      )}
    </div>
  );
}

export default App;
