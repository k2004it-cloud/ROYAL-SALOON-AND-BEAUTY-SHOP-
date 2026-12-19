import { useMemo, useState } from 'react';
import { Plus, Minus, X, AlertTriangle, Pencil, Trash2 } from 'lucide-react';
import type { CatalogItem, CommissionLevel } from '../types';
import { formatKsh } from '../api/client';
import { StatusBadge } from './StatusBadge';

interface CatalogViewProps {
  initialTab?: 'service' | 'product';
  catalog: CatalogItem[];
  onCreateItem: (payload: {
    kind: 'service' | 'product';
    category: string;
    name: string;
    description: string;
    price_ksh: number;
    commission_rates?: Record<CommissionLevel, number>;
    loyalty_rewardable: boolean;
    duration_min: number;
    stock_qty: number;
  }) => Promise<void>;
  onUpdateItem: (id: string, payload: { category: string; name: string; description: string; price_ksh: number; commission_rates?: Record<CommissionLevel, number>; loyalty_rewardable?: boolean; duration_min: number }) => Promise<void>;
  onDeleteItem: (id: string) => Promise<void>;
  onAdjustStock: (id: string, stockDelta: number) => Promise<void>;
}

const SERVICE_CATEGORIES = [
  'Hair & Styling',
  'Color & Treatment',
  'Nails & Atelier',
  'Grooming',
];

export function CatalogView({
  initialTab = 'service',
  catalog,
  onCreateItem,
  onUpdateItem,
  onDeleteItem,
  onAdjustStock,
}: CatalogViewProps) {
  const [tab, setTab] = useState<'service' | 'product'>(initialTab);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState<CatalogItem | null>(null);
  const [deletingItem, setDeletingItem] = useState('');

  const [kind, setKind] = useState<'service' | 'product'>('service');
  const [category, setCategory] = useState('Hair & Styling');
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [priceKsh, setPriceKsh] = useState('3500');
  const [durationMin, setDurationMin] = useState('60');
  const [commissionRates, setCommissionRates] = useState<Record<CommissionLevel, string>>({
    amateur: '',
    advanced: '',
    pro: '',
  });
  const [commissionError, setCommissionError] = useState('');
  const [loyaltyRewardable, setLoyaltyRewardable] = useState(false);
  const [stockQty, setStockQty] = useState('12');
  const [restockQuantities, setRestockQuantities] = useState<Record<string, string>>({});
  const [savingStockFor, setSavingStockFor] = useState('');
  const [stockError, setStockError] = useState('');
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');

  const items = useMemo(
    () => catalog.filter((item) => item.kind === tab),
    [catalog, tab]
  );

  const lowStockItems = useMemo(
    () => catalog.filter((item) => item.kind === 'product' && item.stock_qty <= 5),
    [catalog]
  );

  const openModal = (defaultKind: 'service' | 'product') => {
    setEditingItem(null);
    setKind(defaultKind);
    setCategory(defaultKind === 'service' ? 'Hair & Styling' : 'Retail Products');
    setName('');
    setDescription('');
    setPriceKsh('3500');
    setDurationMin('60');
    setCommissionRates({ amateur: '', advanced: '', pro: '' });
    setLoyaltyRewardable(false);
    setStockQty('12');
    setFormError('');
    setModalOpen(true);
  };

  const openEditModal = (item: CatalogItem) => {
    setEditingItem(item);
    setKind(item.kind);
    setCategory(item.category);
    setName(item.name);
    setDescription(item.description);
    setPriceKsh(String(item.price_ksh));
    setDurationMin(String(item.duration_min));
    const defaultRate = Number((item.commission_rate * 100).toFixed(2));
    setCommissionRates({
      amateur: String(item.commission_rates?.amateur ?? defaultRate),
      advanced: String(item.commission_rates?.advanced ?? defaultRate),
      pro: String(item.commission_rates?.pro ?? defaultRate),
    });
    setLoyaltyRewardable(item.loyalty_rewardable);
    setFormError('');
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    const serviceRates = {
      amateur: Number(commissionRates.amateur),
      advanced: Number(commissionRates.advanced),
      pro: Number(commissionRates.pro),
    };
    if (kind === 'service' && (
      Object.values(commissionRates).some((rate) => !rate.trim())
      || Object.values(serviceRates).some((rate) => !Number.isFinite(rate) || rate < 0 || rate > 100)
    )) {
      setFormError('Set a commission percentage from 0 to 100% for every level.');
      return;
    }
    setSaving(true);
    try {
      if (editingItem) {
        await onUpdateItem(editingItem.id, {
          category, name, description, price_ksh: Number(priceKsh),
          ...(kind === 'service' ? { commission_rates: serviceRates } : {}),
          loyalty_rewardable: kind === 'service' && loyaltyRewardable,
          duration_min: Number(durationMin),
        });
      } else await onCreateItem({
        kind,
        category: kind === 'product' ? 'Retail Products' : category,
        name,
        description,
        price_ksh: Number(priceKsh),
        commission_rates: kind === 'service' ? serviceRates : undefined,
        loyalty_rewardable: kind === 'service' && loyaltyRewardable,
        duration_min: kind === 'service' ? Number(durationMin) : 0,
        stock_qty: kind === 'product' ? Number(stockQty) : 0,
      });
      setTab(kind);
      setModalOpen(false);
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Unable to add item.');
    } finally {
      setSaving(false);
    }
  };

  const deleteService = async (item: CatalogItem) => {
    if (!window.confirm(`Delete the service “${item.name}”? It will be removed from the active service menu.`)) return;
    setDeletingItem(item.id);
    setCommissionError('');
    try {
      await onDeleteItem(item.id);
    } catch (error) {
      setCommissionError(error instanceof Error ? error.message : 'Unable to delete this service.');
    } finally {
      setDeletingItem('');
    }
  };

  const restock = async (item: CatalogItem) => {
    const quantity = Number(restockQuantities[item.id] ?? '1');
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > 10000) {
      setStockError('Enter a whole-number restock quantity from 1 to 10,000.');
      return;
    }
    setStockError('');
    setSavingStockFor(item.id);
    try {
      await onAdjustStock(item.id, quantity);
      setRestockQuantities((current) => ({ ...current, [item.id]: '1' }));
    } catch (error) {
      setStockError(error instanceof Error ? error.message : 'Unable to restock this product.');
    } finally {
      setSavingStockFor('');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <p className="mb-1 text-[10px] font-bold uppercase tracking-[0.24em] text-[#2563EB]">
            {tab === 'service' ? 'Atelier Menu' : 'Stock Management'}
          </p>
          <h1 className="font-serif-editorial text-3xl font-semibold tracking-tight text-[#14213D]">
            {tab === 'service' ? 'Services & Products' : 'Inventory'}
          </h1>
          <p className="text-sm text-[#667085] mt-1">
            {tab === 'service'
              ? 'Manage salon service rates, durations, loyalty eligibility, and available products'
              : 'Review product quantities, low-stock alerts, and stock adjustments'}
          </p>
        </div>

        <button
          type="button"
          onClick={() => openModal(tab)}
          className="h-11 px-5 rounded-lg bg-gradient-to-r from-[#0D6EFD] to-[#0B5ED7] text-white text-sm font-semibold inline-flex items-center gap-2 whitespace-nowrap shrink-0 shadow-[0_10px_22px_-12px_rgba(13,110,253,0.28)]"
        >
          <Plus className="h-4 w-4" />
          {tab === 'service' ? 'Add Service' : 'Add Retail Product'}
        </button>
      </div>

      {/* Low Stock Advisory Banner */}
      {lowStockItems.length > 0 && (
        <div className="rounded-xl bg-[#FFFBEB] border border-[#FDE68A] px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 text-xs font-semibold text-[#B45309]">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>
              {lowStockItems.length} retail product{lowStockItems.length > 1 ? 's' : ''} below
              reorder threshold ({lowStockItems.map((i) => i.name).join(', ')})
            </span>
          </div>
          {tab !== 'product' && (
            <button
              type="button"
              onClick={() => setTab('product')}
              className="text-xs font-bold text-[#B45309] underline"
            >
              Review Stock
            </button>
          )}
        </div>
      )}

      {/* Segmented Switch */}
      <div className="inline-flex items-center gap-1 p-1 rounded-xl bg-white border border-[#E1E7F0]">
        <button
          type="button"
          onClick={() => setTab('service')}
          className={`h-10 px-4 rounded-lg text-xs font-semibold transition-colors ${
            tab === 'service'
              ? 'bg-[#EDE9FE] text-[#6D28D9]'
              : 'text-[#344054] hover:bg-[#F4F7FC]'
          }`}
        >
          Service Menu ({catalog.filter((i) => i.kind === 'service').length})
        </button>
        <button
          type="button"
          onClick={() => setTab('product')}
          className={`h-10 px-4 rounded-lg text-xs font-semibold transition-colors ${
            tab === 'product'
              ? 'bg-[#EDE9FE] text-[#6D28D9]'
              : 'text-[#344054] hover:bg-[#F4F7FC]'
          }`}
        >
          Retail Stock ({catalog.filter((i) => i.kind === 'product').length})
        </button>
      </div>

      {commissionError && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-semibold text-red-700">{commissionError}</p>}
      {stockError && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-semibold text-red-700">{stockError}</p>}

      {/* Table */}
      <div className="salon-card rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-[#F4F7FC] border-b border-[#E1E7F0] text-xs font-semibold text-[#667085]">
                <th className="py-3.5 px-5">SKU</th>
                <th className="py-3.5 px-5">Name & Notes</th>
                <th className="py-3.5 px-5">Category</th>
                <th className="py-3.5 px-5 text-right">
                  {tab === 'service' ? 'Duration' : 'On Hand'}
                </th>
                <th className="py-3.5 px-5 text-right">Unit Price</th>
                {tab === 'service' && <th className="py-3.5 px-5 text-right">Loyalty points</th>}
                {tab === 'service' && <th className="py-3.5 px-5 text-right">Commission by level</th>}
                {tab === 'product' && <th className="py-3.5 px-5 text-right">Adjust Stock</th>}
                <th className="py-3.5 px-5 text-right">Manage</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E1E7F0] text-sm">
              {items.map((item) => {
                const isLow = item.kind === 'product' && item.stock_qty <= 5;
                return (
                  <tr key={item.id} className="hover:bg-[#F4F7FC] transition-colors">
                    <td className="py-3.5 px-5 text-xs font-semibold text-[#667085] tabular-ksh whitespace-nowrap">
                      {item.sku}
                    </td>
                    <td className="py-3.5 px-5">
                      <div className="flex items-center gap-2.5 flex-wrap">
                        <span className="font-semibold text-[#14213D]">{item.name}</span>
                        {isLow && <StatusBadge status="Low Stock" />}
                      </div>
                      {item.description && (
                        <p className="text-xs text-[#667085] mt-0.5">{item.description}</p>
                      )}
                    </td>
                    <td className="py-3.5 px-5 text-xs font-medium text-[#344054] whitespace-nowrap">
                      {item.category}
                    </td>
                    <td className="py-3.5 px-5 text-right tabular-ksh font-semibold text-[#14213D] whitespace-nowrap">
                      {tab === 'service'
                        ? `${item.duration_min} mins`
                        : `${item.stock_qty} units`}
                    </td>
                    <td className="py-3.5 px-5 text-right tabular-ksh font-bold text-[#14213D] whitespace-nowrap">
                      {formatKsh(item.price_ksh)}
                    </td>
                    {tab === 'service' && <td className="px-5 py-3.5 text-right whitespace-nowrap">
                      <span className={'inline-flex rounded-full px-2.5 py-1 text-[10px] font-bold ' + (item.loyalty_rewardable ? 'bg-emerald-50 text-emerald-700' : 'bg-[#F4F7FC] text-[#667085]')}>
                        {item.loyalty_rewardable ? 'Rewardable' : 'No points'}
                      </span>
                    </td>}
                    {tab === 'service' && <td className="py-3 px-5 text-right whitespace-nowrap">
                      <div className="space-y-1 text-[10px] text-[#475467]">
                        {(['amateur', 'advanced', 'pro'] as CommissionLevel[]).map((level) => (
                          <p key={level} className="capitalize">{level}: <strong>{item.commission_rates?.[level] ?? Number((item.commission_rate * 100).toFixed(2))}%</strong></p>
                        ))}
                      </div>
                    </td>}
                    {tab === 'product' && (
                      <td className="py-3.5 px-5 text-right whitespace-nowrap">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => onAdjustStock(item.id, -1)}
                            disabled={item.stock_qty <= 0}
                            aria-label={`Decrease stock for ${item.name}`}
                            className="h-9 w-9 rounded-lg border border-[#E1E7F0] bg-white hover:bg-[#F4F7FC] flex items-center justify-center text-[#14213D] disabled:opacity-40"
                          >
                            <Minus className="h-3.5 w-3.5" />
                          </button>
                          <input
                            type="number"
                            min="1"
                            max="10000"
                            step="1"
                            aria-label={`Restock quantity for ${item.name}`}
                            value={restockQuantities[item.id] ?? '1'}
                            onChange={(event) => setRestockQuantities((current) => ({ ...current, [item.id]: event.target.value }))}
                            className="salon-input h-9 w-16 px-2 text-center text-xs tabular-ksh"
                          />
                          <button
                            type="button"
                            onClick={() => void restock(item)}
                            disabled={savingStockFor === item.id}
                            className="h-9 px-3 rounded-lg bg-[#EDE9FE] hover:bg-[#DDD6FE] text-[#6D28D9] text-xs font-bold disabled:opacity-50"
                          >
                            {savingStockFor === item.id ? 'Saving…' : 'Add stock'}
                          </button>
                        </div>
                      </td>
                    )}
                    {tab === 'product' && <td className="py-3.5 px-5 text-right whitespace-nowrap">
                      <button type="button" onClick={() => openEditModal(item)} className="h-9 px-3 rounded-lg border border-[#DDE6F1] text-xs font-semibold text-[#0B5ED7] inline-flex items-center gap-1.5"><Pencil className="h-3.5 w-3.5" /> Edit</button>
                    </td>}
                    {tab === 'service' && <td className="py-3 px-5 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-2">
                        <button type="button" onClick={() => openEditModal(item)} className="h-9 px-3 rounded-lg border border-[#DDE6F1] text-xs font-semibold text-[#0B5ED7] inline-flex items-center gap-1.5"><Pencil className="h-3.5 w-3.5" /> Edit</button>
                        <button type="button" onClick={() => void deleteService(item)} disabled={deletingItem === item.id} className="h-9 px-3 rounded-lg border border-red-200 text-xs font-semibold text-red-700 inline-flex items-center gap-1.5 disabled:opacity-50"><Trash2 className="h-3.5 w-3.5" /> {deletingItem === item.id ? 'Deleting…' : 'Delete'}</button>
                      </div>
                    </td>}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add Catalog Item Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto overscroll-contain bg-[#071426]/50 p-3 sm:items-center sm:p-4">
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="catalog-modal-title"
            className="salon-sheet my-auto flex max-h-[calc(100dvh-1.5rem)] w-full max-w-lg flex-col overflow-hidden rounded-2xl sm:max-h-[calc(100dvh-2rem)]"
          >
            <div className="flex shrink-0 items-center justify-between border-b border-[#E1E7F0] px-4 py-3 sm:px-6 sm:py-4">
              <h2 id="catalog-modal-title" className="font-serif-editorial text-xl font-semibold text-[#14213D] sm:text-2xl">
                {editingItem ? kind === 'service' ? 'Edit Salon Service' : 'Edit Retail Product' : kind === 'service' ? 'Add Salon Service' : 'Add Retail Product'}
              </h2>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                aria-label="Close modal"
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-[#667085] hover:bg-[#F1F4F9]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="flex min-h-0 flex-1 flex-col">
              <div className="min-h-0 flex-1 space-y-4 overflow-y-auto overscroll-contain px-4 py-4 sm:px-6">
                {formError && (
                  <p role="alert" className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] p-3 text-xs font-semibold text-[#B91C1C]">
                    {formError}
                  </p>
                )}
                {!editingItem && <div className="grid grid-cols-2 gap-3">
                  <button
                    type="button"
                    onClick={() => setKind('service')}
                    className={`h-11 rounded-lg text-xs font-semibold border ${
                      kind === 'service'
                        ? 'bg-[#EDE9FE] border-[#6D28D9] text-[#6D28D9]'
                        : 'bg-white border-[#E1E7F0] text-[#14213D]'
                    }`}
                  >
                    Service
                  </button>
                  <button
                    type="button"
                    onClick={() => setKind('product')}
                    className={`h-11 rounded-lg text-xs font-semibold border ${
                      kind === 'product'
                        ? 'bg-[#EDE9FE] border-[#6D28D9] text-[#6D28D9]'
                        : 'bg-white border-[#E1E7F0] text-[#14213D]'
                    }`}
                  >
                    Retail Product
                  </button>
                </div>}

                <div>
                  <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                    Item Name
                  </label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    required
                    className="salon-input w-full px-3 text-sm text-[#14213D]"
                  />
                </div>

                {kind === 'service' && (
                  <div>
                    <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                      Service Category
                    </label>
                    <select
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      className="salon-input w-full px-3 text-sm text-[#14213D]"
                    >
                      {SERVICE_CATEGORIES.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                {kind === 'service' && <fieldset className="space-y-3 rounded-xl border border-[#E1E7F0] p-4">
                  <legend className="px-1 text-xs font-semibold text-[#344054]">Commission rates by employee level</legend>
                  {(['amateur', 'advanced', 'pro'] as CommissionLevel[]).map((level) => (
                    <label key={level} className="block text-xs font-semibold capitalize text-[#344054]">
                      {level} commission (%)
                      <input type="number" min="0" max="100" step="0.01" value={commissionRates[level]} onChange={(event) => setCommissionRates((current) => ({ ...current, [level]: event.target.value }))} required className="salon-input mt-1 w-full px-3 text-sm text-[#14213D]" />
                    </label>
                  ))}
                  <p className="text-[10px] text-[#64748B]">The employee’s assigned level selects the commission rate for this service. Products do not earn commission.</p>
                </fieldset>}

                {kind === 'service' && <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-[#D8DFFA] bg-[#F8FAFF] p-4">
                  <input type="checkbox" checked={loyaltyRewardable} onChange={(event) => setLoyaltyRewardable(event.target.checked)} className="mt-0.5 h-4 w-4 accent-[#6D28D9]" />
                  <span><span className="block text-xs font-bold text-[#14213D]">Eligible for loyalty points</span><span className="mt-1 block text-[11px] leading-relaxed text-[#667085]">A paid ticket earns 1 point when it includes at least one service with this option enabled. New services start disabled.</span></span>
                </label>}

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                      Price (KSh)
                    </label>
                    <div className="flex items-center salon-input px-3">
                      <span className="text-xs font-semibold text-[#667085] mr-2">KSh</span>
                      <input
                        type="number"
                        min={1}
                        value={priceKsh}
                        onChange={(e) => setPriceKsh(e.target.value)}
                        required
                        className="w-full bg-transparent text-sm font-bold text-[#14213D] tabular-ksh focus:outline-none"
                      />
                    </div>
                  </div>

                  {kind === 'service' ? (
                    <div>
                      <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                        Duration (minutes)
                      </label>
                      <input
                        type="number"
                        min={15}
                        step={15}
                        value={durationMin}
                        onChange={(e) => setDurationMin(e.target.value)}
                        required
                        className="salon-input w-full px-3 text-sm text-[#14213D] tabular-ksh"
                      />
                    </div>
                  ) : !editingItem ? (
                    <div>
                      <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                        Initial Stock
                      </label>
                      <input
                        type="number"
                        min={0}
                        value={stockQty}
                        onChange={(e) => setStockQty(e.target.value)}
                        required
                        className="salon-input w-full px-3 text-sm text-[#14213D] tabular-ksh"
                      />
                    </div>
                  ) : <div />}
                </div>

                <div>
                  <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                    Description
                  </label>
                  <input
                    type="text"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Short service protocol or bottle size"
                    className="salon-input w-full px-3 text-sm text-[#14213D]"
                  />
                </div>
              </div>

              <div className="flex shrink-0 justify-end gap-3 border-t border-[#E1E7F0] bg-inherit px-4 py-3 sm:px-6">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="h-11 px-4 rounded-lg border border-[#E1E7F0] bg-white text-sm font-semibold text-[#14213D]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="h-11 px-5 rounded-lg bg-[#6D28D9] hover:bg-[#5B21B6] text-white text-sm font-semibold disabled:opacity-60"
                >
                  {saving ? 'Saving...' : editingItem ? 'Save Changes' : 'Save Item'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}
