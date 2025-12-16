import { useEffect, useState } from 'react';
import { useMapStore } from '../../store/mapStore';
import { AssetIcon } from '../icons/AssetIcons';
import { Trash2 } from 'lucide-react';
import type { AssetType } from '../../types';

interface DraggableAssetProps {
  assetType: AssetType;
  isHighlighted: boolean;
  assetCount: number;
  onHighlight: () => void;
}

function DraggableAsset({ assetType, isHighlighted, assetCount, onHighlight }: DraggableAssetProps) {
  const handleDragStart = (e: React.DragEvent) => {
    e.dataTransfer.setData('assetTypeId', assetType.id);
    e.dataTransfer.effectAllowed = 'copy';
  };

  return (
    <div
      draggable
      onDragStart={handleDragStart}
      onClick={onHighlight}
      className={`sidebar-asset ${isHighlighted ? 'ring-2 ring-offset-1' : ''}`}
      style={isHighlighted ? {
        backgroundColor: `${assetType.color}15`,
        boxShadow: `0 0 0 2px ${assetType.color}`,
        borderRadius: '8px'
      } : {}}
    >
      <div
        className="w-10 h-10 rounded-full flex items-center justify-center"
        style={{ backgroundColor: `${assetType.color}20`, border: `2px solid ${assetType.color}` }}
      >
        <AssetIcon iconName={assetType.icon_name} size={20} color={assetType.color} />
      </div>
      <div className="flex-1">
        <div className="font-medium text-gray-900">{assetType.name}</div>
        {assetType.default_influence_radius_meters > 0 && (
          <div className="text-xs text-gray-500">
            Raggio: {assetType.default_influence_radius_meters}m
          </div>
        )}
      </div>
      {assetCount > 0 && (
        <div
          className="w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold text-white"
          style={{ backgroundColor: assetType.color }}
        >
          {assetCount}
        </div>
      )}
    </div>
  );
}

interface AssetsSidebarProps {
  isOpen: boolean;
  onClose: () => void;
}

export function AssetsSidebar({ isOpen, onClose }: AssetsSidebarProps) {
  const {
    assetTypes,
    loadAssetTypes,
    canvas,
    selectedAsset,
    deleteSelectedAsset,
    selectAsset,
    updateAsset,
    showInfluenceRadius,
    showAlerts,
    toggleInfluenceRadius,
    toggleAlerts,
    highlightedAssetTypeId,
    setHighlightedAssetType,
    deleteAllAssets,
  } = useMapStore();

  const [customRadius, setCustomRadius] = useState<string>('');
  const [notes, setNotes] = useState<string>('');
  const [showResetConfirm, setShowResetConfirm] = useState(false);

  // Count assets by type
  const getAssetCountByType = (typeId: string) => {
    return canvas?.assets.filter((a) => a.asset_type_id === typeId).length || 0;
  };

  const handleHighlightToggle = (typeId: string) => {
    if (highlightedAssetTypeId === typeId) {
      setHighlightedAssetType(null);
    } else {
      setHighlightedAssetType(typeId);
    }
  };

  const handleResetAllAssets = async () => {
    await deleteAllAssets();
    setShowResetConfirm(false);
  };

  // Sync local state with selected asset
  useEffect(() => {
    if (selectedAsset) {
      setCustomRadius(selectedAsset.custom_influence_radius_meters?.toString() || '');
      setNotes((selectedAsset.metadata as Record<string, string>)?.notes || '');
    } else {
      setCustomRadius('');
      setNotes('');
    }
  }, [selectedAsset]);

  const handleSaveAssetChanges = async () => {
    if (!selectedAsset) return;

    const radiusValue = customRadius === '' ? null : parseFloat(customRadius);
    await updateAsset(selectedAsset.id, {
      custom_influence_radius_meters: radiusValue,
      asset_metadata: { ...selectedAsset.metadata, notes }
    });
  };

  useEffect(() => {
    loadAssetTypes();
  }, [loadAssetTypes]);

  return (
    <div className={`sidebar ${isOpen ? 'open' : ''}`}>
      {/* Header */}
      <div className="p-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">Smart Assets</h2>
          <button
            onClick={onClose}
            className="md:hidden p-2 text-gray-500 hover:text-gray-700"
          >
            ✕
          </button>
        </div>
        <p className="text-sm text-gray-500 mt-1">
          Trascina gli asset sulla planimetria
        </p>
      </div>

      {/* View Settings */}
      <div className="p-4 border-b border-gray-200 bg-gray-50">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">
          Impostazioni Vista
        </h3>
        <div className="space-y-2">
          <label className="flex items-center justify-between cursor-pointer">
            <span className="text-sm text-gray-700">Mostra raggi d'azione</span>
            <button
              onClick={toggleInfluenceRadius}
              className={`relative w-11 h-6 rounded-full transition-colors ${showInfluenceRadius ? 'bg-blue-500' : 'bg-gray-300'}`}
            >
              <span
                className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform ${showInfluenceRadius ? 'translate-x-5' : ''}`}
              />
            </button>
          </label>
          <label className="flex items-center justify-between cursor-pointer">
            <span className="text-sm text-gray-700">Mostra alert</span>
            <button
              onClick={toggleAlerts}
              className={`relative w-11 h-6 rounded-full transition-colors ${showAlerts ? 'bg-blue-500' : 'bg-gray-300'}`}
            >
              <span
                className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform ${showAlerts ? 'translate-x-5' : ''}`}
              />
            </button>
          </label>
        </div>
      </div>

      {/* Asset Types List */}
      <div className="p-4">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">
          Tipi di Asset
        </h3>
        <p className="text-xs text-gray-400 mb-2">
          Clicca per evidenziare sulla mappa
        </p>
        <div className="space-y-2">
          {assetTypes.map((type) => (
            <DraggableAsset
              key={type.id}
              assetType={type}
              isHighlighted={highlightedAssetTypeId === type.id}
              assetCount={getAssetCountByType(type.id)}
              onHighlight={() => handleHighlightToggle(type.id)}
            />
          ))}
        </div>
      </div>

      {/* Selected Asset Info */}
      {selectedAsset && (
        <div className="p-4 border-t border-gray-200 bg-blue-50">
          <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">
            Asset Selezionato
          </h3>
          <div className="bg-white rounded-lg p-3 shadow-sm space-y-3">
            <div className="flex items-center gap-3">
              <div
                className="w-10 h-10 rounded-full flex items-center justify-center"
                style={{
                  backgroundColor: `${selectedAsset.asset_type?.color}20`,
                  border: `2px solid ${selectedAsset.asset_type?.color}`,
                }}
              >
                <AssetIcon
                  iconName={selectedAsset.asset_type?.icon_name || 'help-circle'}
                  size={20}
                  color={selectedAsset.asset_type?.color}
                />
              </div>
              <div className="flex-1">
                <div className="font-medium text-gray-900">
                  {selectedAsset.asset_type?.name}
                </div>
                <div className="text-xs text-gray-500">
                  X: {selectedAsset.pos_x.toFixed(0)}, Y: {selectedAsset.pos_y.toFixed(0)}
                </div>
              </div>
            </div>

            {/* Custom Radius */}
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">
                Raggio custom (m)
              </label>
              <div className="flex gap-2">
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  value={customRadius}
                  onChange={(e) => setCustomRadius(e.target.value)}
                  placeholder={selectedAsset.asset_type?.default_influence_radius_meters?.toString() || '0'}
                  className="flex-1 px-2 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
                <button
                  onClick={handleSaveAssetChanges}
                  className="px-3 py-1.5 text-sm text-white bg-blue-500 rounded-lg hover:bg-blue-600"
                >
                  Salva
                </button>
              </div>
              <p className="text-xs text-gray-400 mt-1">
                Default: {selectedAsset.asset_type?.default_influence_radius_meters || 0}m
              </p>
            </div>

            {/* Notes */}
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">
                Note
              </label>
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                onBlur={handleSaveAssetChanges}
                placeholder="Aggiungi note..."
                rows={2}
                className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
              />
            </div>

            <div className="flex gap-2 pt-2 border-t border-gray-100">
              <button
                onClick={() => selectAsset(null)}
                className="flex-1 px-3 py-2 text-sm text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
              >
                Deseleziona
              </button>
              <button
                onClick={deleteSelectedAsset}
                className="flex-1 px-3 py-2 text-sm text-white bg-red-500 rounded-lg hover:bg-red-600"
              >
                Elimina
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Canvas Info */}
      {canvas && (
        <div className="p-4 border-t border-gray-200">
          <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">
            Info Canvas
          </h3>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-500">Nome:</span>
              <span className="font-medium">{canvas.name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Dimensioni:</span>
              <span className="font-medium">
                {canvas.image_width}×{canvas.image_height} px
              </span>
            </div>
            {canvas.scale_px_per_meter && (
              <div className="flex justify-between">
                <span className="text-gray-500">Scala:</span>
                <span className="font-medium">
                  {canvas.scale_px_per_meter.toFixed(1)} px/m
                </span>
              </div>
            )}
            <div className="flex justify-between">
              <span className="text-gray-500">Asset totali:</span>
              <span className="font-medium">{canvas.assets.length}</span>
            </div>
          </div>

          {/* Reset All Assets Button */}
          {canvas.assets.length > 0 && (
            <button
              onClick={() => setShowResetConfirm(true)}
              className="mt-4 w-full flex items-center justify-center gap-2 px-4 py-2 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg hover:bg-red-100"
            >
              <Trash2 size={16} />
              Elimina tutti gli asset
            </button>
          )}
        </div>
      )}

      {/* Reset Confirmation Modal */}
      {showResetConfirm && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl p-6 w-96 max-w-[90vw]">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-12 h-12 rounded-full bg-red-100 flex items-center justify-center">
                <Trash2 size={24} className="text-red-600" />
              </div>
              <h3 className="text-lg font-semibold text-gray-900">
                Conferma Eliminazione
              </h3>
            </div>
            <p className="text-sm text-gray-600 mb-2">
              Stai per eliminare <strong>{canvas?.assets.length}</strong> asset dalla planimetria.
            </p>
            <p className="text-sm text-red-600 font-medium mb-6">
              ⚠️ Questa operazione non è reversibile!
            </p>
            <div className="flex gap-3">
              <button
                onClick={() => setShowResetConfirm(false)}
                className="flex-1 px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
              >
                Annulla
              </button>
              <button
                onClick={handleResetAllAssets}
                className="flex-1 px-4 py-2 text-white bg-red-600 rounded-lg hover:bg-red-700"
              >
                Elimina Tutti
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
