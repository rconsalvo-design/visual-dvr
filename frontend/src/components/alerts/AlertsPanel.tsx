import { useMapStore } from '../../store/mapStore';
import { AlertTriangle, X } from 'lucide-react';

interface AlertsPanelProps {
  isOpen: boolean;
  onClose: () => void;
}

export function AlertsPanel({ isOpen, onClose }: AlertsPanelProps) {
  const { alerts, selectAsset, canvas } = useMapStore();

  if (!isOpen || alerts.length === 0) return null;

  const getRiskLevelColor = (level: string) => {
    switch (level) {
      case 'critical':
        return 'bg-red-100 border-red-300 text-red-800';
      case 'high':
        return 'bg-orange-100 border-orange-300 text-orange-800';
      case 'medium':
        return 'bg-yellow-100 border-yellow-300 text-yellow-800';
      default:
        return 'bg-gray-100 border-gray-300 text-gray-800';
    }
  };

  const getRiskLevelIcon = (level: string) => {
    const colorClass =
      level === 'critical'
        ? 'text-red-600'
        : level === 'high'
        ? 'text-orange-600'
        : level === 'medium'
        ? 'text-yellow-600'
        : 'text-gray-600';

    return <AlertTriangle size={18} className={colorClass} />;
  };

  const handleAlertClick = (assetId: string) => {
    const asset = canvas?.assets.find((a) => a.id === assetId);
    if (asset) {
      selectAsset(asset);
    }
  };

  return (
    <div className="fixed bottom-4 right-4 w-96 max-w-[calc(100vw-2rem)] bg-white rounded-xl shadow-xl border border-gray-200 z-50">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200">
        <div className="flex items-center gap-2">
          <AlertTriangle size={20} className="text-amber-600" />
          <h3 className="font-semibold text-gray-900">
            Alert di Prossimità ({alerts.length})
          </h3>
        </div>
        <button
          onClick={onClose}
          className="p-1 text-gray-500 hover:text-gray-700 rounded-lg hover:bg-gray-100"
        >
          <X size={18} />
        </button>
      </div>

      {/* Alert list */}
      <div className="max-h-80 overflow-y-auto p-2">
        {alerts.map((alert, index) => (
          <div
            key={`${alert.source_asset_id}-${alert.affected_asset_id}-${index}`}
            className={`p-3 mb-2 rounded-lg border cursor-pointer hover:opacity-80 transition-opacity ${getRiskLevelColor(
              alert.risk_level
            )}`}
            onClick={() => handleAlertClick(alert.affected_asset_id)}
          >
            <div className="flex items-start gap-2">
              {getRiskLevelIcon(alert.risk_level)}
              <div className="flex-1 min-w-0">
                <div className="font-medium text-sm">{alert.message}</div>
                <div className="text-xs mt-1 opacity-75">
                  Distanza: {alert.distance_meters}m | Tipo: {alert.risk_type}
                </div>
              </div>
              <span className="text-xs font-semibold uppercase px-2 py-0.5 rounded-full bg-white bg-opacity-50">
                {alert.risk_level}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
