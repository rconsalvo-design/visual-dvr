import { useState } from 'react';
import { useMapStore } from '../../store/mapStore';
import { dvrApi } from '../../api/client';
import { Ruler, AlertTriangle, Menu, X, Move, FileText, FileDown, Loader2 } from 'lucide-react';

interface ToolbarProps {
  onToggleSidebar: () => void;
  sidebarOpen: boolean;
}

export function Toolbar({ onToggleSidebar, sidebarOpen }: ToolbarProps) {
  const {
    canvas,
    calibrationMode,
    calibrationPoints,
    setCalibrationMode,
    submitCalibration,
    alerts,
    measureMode,
    measuredDistance,
    startMeasure,
    clearMeasure,
  } = useMapStore();

  const [distanceInput, setDistanceInput] = useState('1');
  const [isGeneratingPdf, setIsGeneratingPdf] = useState(false);
  const [isGeneratingDocx, setIsGeneratingDocx] = useState(false);
  const [showDvrMenu, setShowDvrMenu] = useState(false);

  const handleDownloadPdf = async () => {
    if (!canvas) return;
    setIsGeneratingPdf(true);
    try {
      await dvrApi.downloadPdf(canvas.id);
    } catch (err) {
      console.error('PDF generation failed:', err);
      alert('Errore nella generazione del PDF');
    } finally {
      setIsGeneratingPdf(false);
      setShowDvrMenu(false);
    }
  };

  const handleDownloadDocx = async () => {
    if (!canvas) return;
    setIsGeneratingDocx(true);
    try {
      await dvrApi.downloadDocx(canvas.id);
    } catch (err) {
      console.error('DOCX generation failed:', err);
      alert('Errore nella generazione del DOCX. Il template Word potrebbe non essere configurato.');
    } finally {
      setIsGeneratingDocx(false);
      setShowDvrMenu(false);
    }
  };

  const handleStartCalibration = () => {
    setCalibrationMode('point1');
  };

  const handleCancelCalibration = () => {
    setCalibrationMode('none');
  };

  const handleSubmitCalibration = () => {
    const distance = parseFloat(distanceInput);
    if (distance > 0) {
      submitCalibration(distance);
    }
  };

  // Show modal when both points are set
  const showDistanceModal =
    calibrationMode === 'distance' &&
    calibrationPoints.point1 &&
    calibrationPoints.point2;

  return (
    <>
      <header className="h-16 bg-white border-b border-gray-200 flex items-center justify-between px-4 z-10">
        {/* Left section */}
        <div className="flex items-center gap-4">
          <button
            onClick={onToggleSidebar}
            className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg md:hidden"
          >
            {sidebarOpen ? <X size={24} /> : <Menu size={24} />}
          </button>

          <div>
            <h1 className="text-lg font-semibold text-gray-900">
              {canvas?.name || 'Visual DVR'}
            </h1>
            {canvas?.scale_px_per_meter && (
              <p className="text-xs text-gray-500">
                Scala: {canvas.scale_px_per_meter.toFixed(1)} px/m
              </p>
            )}
          </div>
        </div>

        {/* Center section - Calibration status */}
        {calibrationMode !== 'none' && (
          <div className="flex items-center gap-2 px-4 py-2 bg-red-50 border border-red-200 rounded-lg">
            <Ruler size={18} className="text-red-600" />
            <span className="text-sm text-red-700 font-medium">
              {calibrationMode === 'point1' && 'Clicca il primo punto'}
              {calibrationMode === 'point2' && 'Clicca il secondo punto'}
              {calibrationMode === 'distance' && 'Inserisci la distanza'}
            </span>
            <button
              onClick={handleCancelCalibration}
              className="ml-2 text-red-600 hover:text-red-800"
            >
              <X size={18} />
            </button>
          </div>
        )}

        {/* Center section - Measure mode status */}
        {measureMode !== 'none' && calibrationMode === 'none' && (
          <div className="flex items-center gap-2 px-4 py-2 bg-indigo-50 border border-indigo-200 rounded-lg">
            <Move size={18} className="text-indigo-600" />
            <span className="text-sm text-indigo-700 font-medium">
              {measureMode === 'point1' && 'Clicca il primo punto'}
              {measureMode === 'point2' && 'Clicca il secondo punto'}
              {measureMode === 'done' && measuredDistance !== null && (
                <>Distanza: <strong>{measuredDistance.toFixed(2)} m</strong></>
              )}
              {measureMode === 'done' && measuredDistance === null && 'Calibra prima la scala'}
            </span>
            <button
              onClick={clearMeasure}
              className="ml-2 text-indigo-600 hover:text-indigo-800"
              title="Chiudi"
            >
              <X size={18} />
            </button>
          </div>
        )}

        {/* Right section */}
        <div className="flex items-center gap-3">
          {/* Alerts indicator */}
          {alerts.length > 0 && (
            <div className="flex items-center gap-2 px-3 py-1.5 bg-amber-50 border border-amber-200 rounded-lg">
              <AlertTriangle size={18} className="text-amber-600" />
              <span className="text-sm font-medium text-amber-700">
                {alerts.length} Alert{alerts.length > 1 ? 's' : ''}
              </span>
            </div>
          )}

          {/* Calibration button */}
          {canvas && !canvas.scale_px_per_meter && calibrationMode === 'none' && (
            <button
              onClick={handleStartCalibration}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
            >
              <Ruler size={18} />
              <span>Calibra Scala</span>
            </button>
          )}

          {/* Measure button - only when calibrated */}
          {canvas?.scale_px_per_meter && calibrationMode === 'none' && measureMode === 'none' && (
            <button
              onClick={startMeasure}
              className="flex items-center gap-2 px-3 py-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg"
              title="Misura distanza"
            >
              <Move size={18} />
            </button>
          )}

          {/* Re-calibrate button */}
          {canvas?.scale_px_per_meter && calibrationMode === 'none' && measureMode === 'none' && (
            <button
              onClick={handleStartCalibration}
              className="flex items-center gap-2 px-3 py-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg"
              title="Ricalibra"
            >
              <Ruler size={18} />
            </button>
          )}

          {/* DVR Export button - only when calibrated */}
          {canvas?.scale_px_per_meter && calibrationMode === 'none' && measureMode === 'none' && (
            <div className="relative">
              <button
                onClick={() => setShowDvrMenu(!showDvrMenu)}
                className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700"
                title="Genera DVR"
              >
                <FileText size={18} />
                <span className="hidden sm:inline">Stampa DVR</span>
              </button>

              {/* Dropdown menu */}
              {showDvrMenu && (
                <div className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg border border-gray-200 py-1 z-50">
                  <button
                    onClick={handleDownloadPdf}
                    disabled={isGeneratingPdf}
                    className="w-full flex items-center gap-3 px-4 py-2 text-left text-gray-700 hover:bg-gray-100 disabled:opacity-50"
                  >
                    {isGeneratingPdf ? (
                      <Loader2 size={18} className="animate-spin" />
                    ) : (
                      <FileDown size={18} className="text-red-500" />
                    )}
                    <span>Scarica PDF</span>
                  </button>
                  <button
                    onClick={handleDownloadDocx}
                    disabled={isGeneratingDocx}
                    className="w-full flex items-center gap-3 px-4 py-2 text-left text-gray-700 hover:bg-gray-100 disabled:opacity-50"
                  >
                    {isGeneratingDocx ? (
                      <Loader2 size={18} className="animate-spin" />
                    ) : (
                      <FileDown size={18} className="text-blue-500" />
                    )}
                    <span>Scarica Word</span>
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </header>

      {/* Calibration Distance Modal */}
      {showDistanceModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl p-6 w-96 max-w-[90vw]">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Inserisci Distanza Reale
            </h3>
            <p className="text-sm text-gray-600 mb-4">
              Quanto misura in metri la linea che hai tracciato?
            </p>
            <div className="flex items-center gap-2 mb-6">
              <input
                type="number"
                value={distanceInput}
                onChange={(e) => setDistanceInput(e.target.value)}
                min="0.1"
                step="0.1"
                className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                autoFocus
              />
              <span className="text-gray-600 font-medium">metri</span>
            </div>
            <div className="flex gap-3">
              <button
                onClick={handleCancelCalibration}
                className="flex-1 px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
              >
                Annulla
              </button>
              <button
                onClick={handleSubmitCalibration}
                className="flex-1 px-4 py-2 text-white bg-blue-600 rounded-lg hover:bg-blue-700"
              >
                Conferma
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
