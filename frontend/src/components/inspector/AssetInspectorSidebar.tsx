import { useEffect, useState, useCallback } from 'react';
import { X, ChevronDown, ChevronRight, AlertTriangle, Shield, Plus, Trash2, Save } from 'lucide-react';
import { assetApi } from '../../api/client';
import { AssetIcon } from '../icons/AssetIcons';
import type { AssetFullDetails, AssetRiskItem, CustomRisk, AssetRiskConfig, PreventionMeasure } from '../../types';

interface AssetInspectorSidebarProps {
  assetId: string | null;
  onClose: () => void;
  onAssetUpdated?: () => void;
}

const RISK_LEVEL_COLORS = {
  critical: { bg: 'bg-red-100', text: 'text-red-700', border: 'border-red-300' },
  high: { bg: 'bg-orange-100', text: 'text-orange-700', border: 'border-orange-300' },
  medium: { bg: 'bg-yellow-100', text: 'text-yellow-700', border: 'border-yellow-300' },
  low: { bg: 'bg-green-100', text: 'text-green-700', border: 'border-green-300' },
};

const MEASURE_TYPE_COLORS: Record<string, string> = {
  DPI: 'bg-blue-100 text-blue-700',
  PROCEDURA: 'bg-green-100 text-green-700',
  FORMAZIONE: 'bg-orange-100 text-orange-700',
  TECNICA: 'bg-purple-100 text-purple-700',
  ORGANIZZATIVA: 'bg-pink-100 text-pink-700',
};

function RiskLevelBadge({ level }: { level: string }) {
  const colors = RISK_LEVEL_COLORS[level as keyof typeof RISK_LEVEL_COLORS] || RISK_LEVEL_COLORS.low;
  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded ${colors.bg} ${colors.text}`}>
      {level.toUpperCase()}
    </span>
  );
}

function MeasureTypeBadge({ type }: { type: string }) {
  const colorClass = MEASURE_TYPE_COLORS[type] || 'bg-gray-100 text-gray-700';
  return (
    <span className={`px-1.5 py-0.5 text-[10px] font-medium rounded ${colorClass}`}>
      {type}
    </span>
  );
}

function MeasureItem({ measure }: { measure: PreventionMeasure }) {
  return (
    <div className="pl-4 py-1.5 border-l-2 border-gray-200">
      <div className="flex items-start gap-2">
        <MeasureTypeBadge type={measure.measure_type} />
        <span className="text-xs text-gray-700 flex-1">{measure.description}</span>
        {measure.mandatory && (
          <span className="text-[10px] text-red-600 font-medium">OBB.</span>
        )}
      </div>
      {measure.frequency && (
        <div className="text-[10px] text-gray-500 mt-0.5 pl-1">
          Freq: {measure.frequency}
        </div>
      )}
    </div>
  );
}

function RiskItem({
  risk,
  isActive,
  onToggle,
  expanded,
  onToggleExpand,
}: {
  risk: AssetRiskItem;
  isActive: boolean;
  onToggle: () => void;
  expanded: boolean;
  onToggleExpand: () => void;
}) {
  return (
    <div className={`border rounded-lg overflow-hidden ${isActive ? 'border-gray-300' : 'border-gray-200 opacity-60'}`}>
      <div
        className={`flex items-center gap-2 p-3 cursor-pointer ${isActive ? 'bg-white' : 'bg-gray-50'}`}
        onClick={onToggleExpand}
      >
        <button
          onClick={(e) => {
            e.stopPropagation();
            onToggle();
          }}
          className={`w-5 h-5 rounded border-2 flex items-center justify-center ${
            isActive ? 'bg-blue-500 border-blue-500' : 'border-gray-300'
          }`}
        >
          {isActive && (
            <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
            </svg>
          )}
        </button>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="font-medium text-sm text-gray-900 truncate">{risk.title}</span>
            <RiskLevelBadge level={risk.risk_level} />
          </div>
          <div className="text-xs text-gray-500 truncate">{risk.code}</div>
        </div>
        {expanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
      </div>

      {expanded && isActive && (
        <div className="p-3 bg-gray-50 border-t border-gray-200 space-y-3">
          {risk.legal_reference && (
            <div className="text-xs">
              <span className="font-medium text-gray-600">Rif. Normativo: </span>
              <span className="text-gray-700">{risk.legal_reference}</span>
            </div>
          )}
          <div className="text-xs">
            <span className="font-medium text-gray-600">Rischio: </span>
            <span className="text-gray-700">P={risk.probability} × D={risk.severity} = R{risk.probability * risk.severity}</span>
          </div>
          {risk.measures.length > 0 && (
            <div>
              <div className="text-xs font-medium text-gray-600 mb-2">
                Misure di Prevenzione ({risk.measures.length})
              </div>
              <div className="space-y-1">
                {risk.measures.map((m) => (
                  <MeasureItem key={m.code} measure={m} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function CustomRiskForm({
  risk,
  onSave,
  onCancel,
}: {
  risk?: CustomRisk;
  onSave: (risk: CustomRisk) => void;
  onCancel: () => void;
}) {
  const [title, setTitle] = useState(risk?.title || '');
  const [description, setDescription] = useState(risk?.description || '');
  const [severity, setSeverity] = useState(risk?.severity || 2);
  const [probability, setProbability] = useState(risk?.probability || 2);
  const [measuresText, setMeasuresText] = useState(risk?.measures.join('\n') || '');

  const handleSubmit = () => {
    if (!title.trim()) return;
    onSave({
      id: risk?.id,
      title: title.trim(),
      description: description.trim(),
      severity,
      probability,
      measures: measuresText.split('\n').filter((m) => m.trim()),
    });
  };

  return (
    <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg space-y-3">
      <input
        type="text"
        placeholder="Titolo rischio"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded focus:ring-2 focus:ring-blue-500"
      />
      <textarea
        placeholder="Descrizione"
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        rows={2}
        className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded focus:ring-2 focus:ring-blue-500 resize-none"
      />
      <div className="flex gap-3">
        <div className="flex-1">
          <label className="text-xs text-gray-600">Probabilità (1-4)</label>
          <input
            type="number"
            min={1}
            max={4}
            value={probability}
            onChange={(e) => setProbability(Number(e.target.value))}
            className="w-full px-2 py-1 text-sm border border-gray-300 rounded"
          />
        </div>
        <div className="flex-1">
          <label className="text-xs text-gray-600">Danno (1-4)</label>
          <input
            type="number"
            min={1}
            max={4}
            value={severity}
            onChange={(e) => setSeverity(Number(e.target.value))}
            className="w-full px-2 py-1 text-sm border border-gray-300 rounded"
          />
        </div>
      </div>
      <textarea
        placeholder="Misure di prevenzione (una per riga)"
        value={measuresText}
        onChange={(e) => setMeasuresText(e.target.value)}
        rows={3}
        className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded focus:ring-2 focus:ring-blue-500 resize-none"
      />
      <div className="flex gap-2">
        <button
          onClick={handleSubmit}
          className="flex-1 px-3 py-1.5 text-sm text-white bg-blue-500 rounded hover:bg-blue-600"
        >
          Salva
        </button>
        <button
          onClick={onCancel}
          className="px-3 py-1.5 text-sm text-gray-700 bg-gray-100 rounded hover:bg-gray-200"
        >
          Annulla
        </button>
      </div>
    </div>
  );
}

export function AssetInspectorSidebar({ assetId, onClose, onAssetUpdated }: AssetInspectorSidebarProps) {
  const [asset, setAsset] = useState<AssetFullDetails | null>(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Local state for edits
  const [customName, setCustomName] = useState('');
  const [customRadius, setCustomRadius] = useState('');
  const [activeRisks, setActiveRisks] = useState<Record<string, AssetRiskConfig>>({});
  const [customRisks, setCustomRisks] = useState<CustomRisk[]>([]);
  const [expandedRisks, setExpandedRisks] = useState<Set<string>>(new Set());
  const [showAddCustomRisk, setShowAddCustomRisk] = useState(false);

  // Active tab
  const [activeTab, setActiveTab] = useState<'general' | 'risks'>('risks');

  const loadAsset = useCallback(async () => {
    if (!assetId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await assetApi.getFullDetails(assetId);
      setAsset(data);
      setCustomName(data.custom_name || '');
      setCustomRadius(data.custom_influence_radius_meters?.toString() || '');
      setCustomRisks(data.custom_risks);

      // Build activeRisks state from template_risks
      const risksConfig: Record<string, AssetRiskConfig> = {};
      for (const risk of data.template_risks) {
        risksConfig[risk.code] = {
          is_active: risk.is_active,
          notes: risk.notes || undefined,
        };
      }
      setActiveRisks(risksConfig);
    } catch (err) {
      setError('Errore nel caricamento dei dettagli');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [assetId]);

  useEffect(() => {
    loadAsset();
  }, [loadAsset]);

  const handleSave = async () => {
    if (!assetId) return;
    setSaving(true);
    try {
      const radiusValue = customRadius === '' ? undefined : parseFloat(customRadius);
      await assetApi.updateRisks(assetId, {
        active_risks: activeRisks,
        custom_risks: customRisks,
        custom_name: customName || undefined,
        custom_influence_radius_meters: radiusValue,
      });
      await loadAsset();
      onAssetUpdated?.();
    } catch (err) {
      setError('Errore nel salvataggio');
      console.error(err);
    } finally {
      setSaving(false);
    }
  };

  const toggleRisk = (code: string) => {
    setActiveRisks((prev) => ({
      ...prev,
      [code]: {
        ...prev[code],
        is_active: !prev[code]?.is_active,
      },
    }));
  };

  const toggleExpandRisk = (code: string) => {
    setExpandedRisks((prev) => {
      const next = new Set(prev);
      if (next.has(code)) {
        next.delete(code);
      } else {
        next.add(code);
      }
      return next;
    });
  };

  const handleAddCustomRisk = (risk: CustomRisk) => {
    setCustomRisks((prev) => [...prev, risk]);
    setShowAddCustomRisk(false);
  };

  const handleRemoveCustomRisk = (index: number) => {
    setCustomRisks((prev) => prev.filter((_, i) => i !== index));
  };

  if (!assetId) return null;

  return (
    <div className="fixed right-0 top-0 h-full w-96 bg-white shadow-xl z-50 flex flex-col">
      {/* Header */}
      <div className="p-4 border-b border-gray-200 flex items-center gap-3">
        {asset && (
          <div
            className="w-10 h-10 rounded-full flex items-center justify-center"
            style={{
              backgroundColor: `${asset.asset_type?.color}20`,
              border: `2px solid ${asset.asset_type?.color}`,
            }}
          >
            <AssetIcon
              iconName={asset.asset_type?.icon_name || 'help-circle'}
              size={20}
              color={asset.asset_type?.color}
            />
          </div>
        )}
        <div className="flex-1 min-w-0">
          <h2 className="font-semibold text-gray-900 truncate">
            {asset?.display_name || 'Caricamento...'}
          </h2>
          <p className="text-xs text-gray-500">{asset?.asset_type?.name}</p>
        </div>
        <button
          onClick={onClose}
          className="p-2 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100"
        >
          <X size={20} />
        </button>
      </div>

      {/* Stats Summary */}
      {asset && (
        <div className="p-3 bg-gray-50 border-b border-gray-200 flex gap-3">
          <div className="flex-1 text-center">
            <div className="text-lg font-semibold text-gray-900">{asset.active_risks_count}</div>
            <div className="text-[10px] text-gray-500 uppercase">Rischi Attivi</div>
          </div>
          {asset.critical_risks_count > 0 && (
            <div className="flex-1 text-center">
              <div className="text-lg font-semibold text-red-600">{asset.critical_risks_count}</div>
              <div className="text-[10px] text-gray-500 uppercase">Critici</div>
            </div>
          )}
          {asset.high_risks_count > 0 && (
            <div className="flex-1 text-center">
              <div className="text-lg font-semibold text-orange-600">{asset.high_risks_count}</div>
              <div className="text-[10px] text-gray-500 uppercase">Alti</div>
            </div>
          )}
        </div>
      )}

      {/* Tabs */}
      <div className="flex border-b border-gray-200">
        <button
          onClick={() => setActiveTab('general')}
          className={`flex-1 py-2.5 text-sm font-medium ${
            activeTab === 'general'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          Generale
        </button>
        <button
          onClick={() => setActiveTab('risks')}
          className={`flex-1 py-2.5 text-sm font-medium ${
            activeTab === 'risks'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          Valutazione Rischi
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto">
        {loading ? (
          <div className="p-8 text-center text-gray-500">Caricamento...</div>
        ) : error ? (
          <div className="p-4 m-4 bg-red-50 text-red-700 rounded-lg">{error}</div>
        ) : asset ? (
          <>
            {activeTab === 'general' && (
              <div className="p-4 space-y-4">
                {/* Custom Name */}
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">
                    Nome personalizzato
                  </label>
                  <input
                    type="text"
                    value={customName}
                    onChange={(e) => setCustomName(e.target.value)}
                    placeholder={asset.asset_type?.name}
                    className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>

                {/* Custom Radius */}
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">
                    Raggio di influenza (m)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    value={customRadius}
                    onChange={(e) => setCustomRadius(e.target.value)}
                    placeholder={asset.asset_type?.default_influence_radius_meters?.toString() || '0'}
                    className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                  <p className="text-xs text-gray-400 mt-1">
                    Default: {asset.asset_type?.default_influence_radius_meters || 0}m
                  </p>
                </div>

                {/* Position */}
                <div className="pt-3 border-t border-gray-200">
                  <div className="text-xs font-medium text-gray-600 mb-2">Posizione</div>
                  <div className="grid grid-cols-2 gap-3 text-sm">
                    <div>
                      <span className="text-gray-500">X: </span>
                      <span className="font-medium">{asset.pos_x.toFixed(0)} px</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Y: </span>
                      <span className="font-medium">{asset.pos_y.toFixed(0)} px</span>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'risks' && (
              <div className="p-4 space-y-4">
                {/* Template Risks */}
                <div>
                  <div className="flex items-center gap-2 mb-3">
                    <Shield size={16} className="text-blue-500" />
                    <span className="text-sm font-medium text-gray-700">
                      Rischi da Template ({asset.template_risks.length})
                    </span>
                  </div>
                  <div className="space-y-2">
                    {asset.template_risks.map((risk) => (
                      <RiskItem
                        key={risk.code}
                        risk={risk}
                        isActive={activeRisks[risk.code]?.is_active !== false}
                        onToggle={() => toggleRisk(risk.code)}
                        expanded={expandedRisks.has(risk.code)}
                        onToggleExpand={() => toggleExpandRisk(risk.code)}
                      />
                    ))}
                    {asset.template_risks.length === 0 && (
                      <p className="text-sm text-gray-500 italic">
                        Nessun rischio definito per questo tipo di asset
                      </p>
                    )}
                  </div>
                </div>

                {/* Custom Risks */}
                <div className="pt-4 border-t border-gray-200">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <AlertTriangle size={16} className="text-orange-500" />
                      <span className="text-sm font-medium text-gray-700">
                        Rischi Custom ({customRisks.length})
                      </span>
                    </div>
                    <button
                      onClick={() => setShowAddCustomRisk(true)}
                      className="flex items-center gap-1 text-xs text-blue-600 hover:text-blue-700"
                    >
                      <Plus size={14} />
                      Aggiungi
                    </button>
                  </div>

                  {showAddCustomRisk && (
                    <CustomRiskForm
                      onSave={handleAddCustomRisk}
                      onCancel={() => setShowAddCustomRisk(false)}
                    />
                  )}

                  <div className="space-y-2 mt-2">
                    {customRisks.map((risk, index) => (
                      <div
                        key={risk.id || index}
                        className="p-3 bg-orange-50 border border-orange-200 rounded-lg"
                      >
                        <div className="flex items-start justify-between">
                          <div>
                            <div className="font-medium text-sm text-gray-900">{risk.title}</div>
                            <div className="text-xs text-gray-600 mt-0.5">{risk.description}</div>
                            <div className="text-xs text-gray-500 mt-1">
                              P={risk.probability} × D={risk.severity} = R{risk.probability * risk.severity}
                            </div>
                          </div>
                          <button
                            onClick={() => handleRemoveCustomRisk(index)}
                            className="p-1 text-red-500 hover:text-red-700"
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                        {risk.measures.length > 0 && (
                          <div className="mt-2 text-xs text-gray-600">
                            <span className="font-medium">Misure:</span>
                            <ul className="mt-1 list-disc list-inside">
                              {risk.measures.map((m, i) => (
                                <li key={i}>{m}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </>
        ) : null}
      </div>

      {/* Footer */}
      <div className="p-4 border-t border-gray-200 bg-gray-50">
        <button
          onClick={handleSave}
          disabled={saving}
          className="w-full flex items-center justify-center gap-2 px-4 py-2.5 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Save size={16} />
          {saving ? 'Salvataggio...' : 'Salva Modifiche'}
        </button>
      </div>
    </div>
  );
}
