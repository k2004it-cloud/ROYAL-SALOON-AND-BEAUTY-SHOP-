import { useMemo, useState } from 'react';
import { Plus, Search, X, ShoppingBag, Minus } from 'lucide-react';
import type { Client, Stylist } from '../types';
import { formatKsh } from '../api/client';
import { StylistAvatar } from './StylistAvatar';

interface ClientsViewProps {
  clients: Client[];
  stylists: Stylist[];
  onCreateClient: (payload: {
    name: string;
    phone: string;
    email?: string;
    preferred_stylist_id?: string;
    formula_notes?: string;
  }) => Promise<void>;
  onUpdateClient: (
    id: string,
    payload: Partial<{
      name: string;
      phone: string;
      email: string;
      preferred_stylist_id: string;
      formula_notes: string;
    }>
  ) => Promise<void>;
  onOpenPosForClient: (clientId: string) => void;
  onAdjustLoyalty: (clientId: string, delta: number) => Promise<void>;
  showFinancials: boolean;
}

export function ClientsView({
  clients,
  stylists,
  onCreateClient,
  onUpdateClient,
  onOpenPosForClient,
  onAdjustLoyalty,
  showFinancials,
}: ClientsViewProps) {
  const [query, setQuery] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [editingClient, setEditingClient] = useState<Client | null>(null);

  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [preferredStylistId, setPreferredStylistId] = useState('');
  const [formulaNotes, setFormulaNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');
  const [selectedExistingClient, setSelectedExistingClient] = useState<Client | null>(null);
  const [loyaltyBusy, setLoyaltyBusy] = useState('');
  const [loyaltyError, setLoyaltyError] = useState('');

  const changeLoyalty = async (client: Client, delta: number) => {
    setLoyaltyBusy(client.id); setLoyaltyError('');
    try { await onAdjustLoyalty(client.id, delta); }
    catch (error) { setLoyaltyError(error instanceof Error ? error.message : 'Unable to adjust loyalty points.'); }
    finally { setLoyaltyBusy(''); }
  };

  const stylistMap = useMemo(
    () => new Map(stylists.map((s) => [s.id, s])),
    [stylists]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return clients;
    return clients.filter(
      (c) =>
        c.name.toLowerCase().includes(q) ||
        c.phone.toLowerCase().includes(q) ||
        c.formula_notes.toLowerCase().includes(q)
    );
  }, [clients, query]);

  const matchingClients = useMemo(() => {
    if (editingClient || selectedExistingClient) return [];
    const nameQuery = name.trim().toLowerCase();
    const phoneQuery = phone.replace(/\D/g, '');
    const hasNameQuery = nameQuery.length >= 2;
    const hasPhoneQuery = phoneQuery.length >= 2;
    if (!hasNameQuery && !hasPhoneQuery) return [];

    return clients.filter((client) => {
      const matchesName = hasNameQuery && client.name.toLowerCase().includes(nameQuery);
      const matchesPhone = hasPhoneQuery && client.phone.replace(/\D/g, '').includes(phoneQuery);
      return hasNameQuery && hasPhoneQuery
        ? matchesName && matchesPhone
        : matchesName || matchesPhone;
    }).slice(0, 5);
  }, [clients, editingClient, name, phone, selectedExistingClient]);

  const openNewModal = () => {
    setEditingClient(null);
    setSelectedExistingClient(null);
    setName('');
    setPhone('');
    setEmail('');
    setPreferredStylistId(stylists[0]?.id ?? '');
    setFormulaNotes('');
    setFormError('');
    setModalOpen(true);
  };

  const openEditModal = (client: Client) => {
    setEditingClient(client);
    setSelectedExistingClient(null);
    setName(client.name);
    setPhone(client.phone);
    setEmail(client.email);
    setPreferredStylistId(client.preferred_stylist_id || '');
    setFormulaNotes(client.formula_notes);
    setFormError('');
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedExistingClient) {
      setModalOpen(false);
      onOpenPosForClient(selectedExistingClient.id);
      return;
    }
    setFormError('');
    setSaving(true);
    try {
      if (editingClient) {
        await onUpdateClient(editingClient.id, {
          name,
          phone,
          email,
          preferred_stylist_id: preferredStylistId,
          formula_notes: formulaNotes,
        });
      } else {
        await onCreateClient({
          name,
          phone,
          email,
          preferred_stylist_id: preferredStylistId,
          formula_notes: formulaNotes,
        });
      }
      setModalOpen(false);
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Unable to save client.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <p className="mb-1 text-[10px] font-bold uppercase tracking-[0.24em] text-[#2563EB]">Guest Experience</p>
          <h1 className="font-serif-editorial text-3xl font-semibold tracking-tight text-[#14213D]">
            Clients & Formulas
          </h1>
          <p className="text-sm text-[#667085] mt-1">
            {clients.length} client profiles with color formulas, texture notes, and visit spend
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="relative w-full sm:w-72">
            <Search className="h-4 w-4 text-[#667085] absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search name, phone, formula..."
              className="salon-input w-full pl-10 pr-3 text-sm text-[#14213D]"
            />
          </div>
          <button
            type="button"
            onClick={openNewModal}
            className="h-11 px-5 rounded-lg bg-gradient-to-r from-[#0D6EFD] to-[#0B5ED7] text-white text-sm font-semibold inline-flex items-center gap-2 whitespace-nowrap shrink-0 shadow-[0_10px_22px_-12px_rgba(13,110,253,0.28)]"
          >
            <Plus className="h-4 w-4" />
            Add Client
          </button>
        </div>
      </div>

      {/* Compact client directory */}
      {loyaltyError && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-semibold text-red-700">{loyaltyError}</p>}
      {filtered.length === 0 ? (
        <div className="salon-card rounded-2xl p-10 text-center">
          <p className="text-sm font-semibold text-[#14213D]">No client profiles match your search</p>
          <p className="mt-1 text-xs text-[#667085]">Try another query or create a new client profile.</p>
        </div>
      ) : (
        <section className="salon-card overflow-hidden rounded-2xl">
          <div className="flex items-center justify-between gap-3 border-b border-[#E1E7F0] px-4 py-3 sm:px-5">
            <div>
              <p className="text-sm font-semibold text-[#14213D]">Client directory</p>
              <p className="mt-0.5 text-xs text-[#667085]">Showing {filtered.length} of {clients.length} clients</p>
            </div>
            <span className="hidden rounded-full bg-[#F4F7FC] px-3 py-1 text-[11px] font-semibold text-[#667085] sm:inline-flex">Sorted by name</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[790px] border-collapse text-left">
              <thead>
                <tr className="bg-[#F8FAFD] text-[10px] font-bold uppercase tracking-[0.12em] text-[#667085]">
                  <th scope="col" className="px-5 py-3 font-bold">Client</th>
                  <th scope="col" className="px-3 py-3 text-center font-bold">Visits</th>
                  <th scope="col" className="px-3 py-3 text-center font-bold">Loyalty</th>
                  <th scope="col" className="px-3 py-3 font-bold">Preferred stylist</th>
                  {showFinancials && <th scope="col" className="px-3 py-3 text-right font-bold">Lifetime</th>}
                  <th scope="col" className="px-5 py-3 text-right font-bold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E8EDF4]">
                {filtered.map((client) => {
                  const pref = stylistMap.get(client.preferred_stylist_id);
                  const points = client.loyalty_points || 0;
                  const initials = client.name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase();
                  return (
                    <tr key={client.id} className="transition-colors hover:bg-[#F8FAFD]">
                      <td className="w-[38%] px-5 py-3">
                        <div className="flex min-w-0 items-center gap-3">
                          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#EDE9FE] text-sm font-bold text-[#6D28D9]">{initials}</span>
                          <div className="min-w-0">
                            <p className="truncate text-sm font-semibold text-[#14213D]">{client.name}</p>
                            <p className="truncate text-xs text-[#667085] tabular-ksh">{client.phone || 'No phone number'}{client.email ? ' · ' + client.email : ''}</p>
                            <p className="truncate text-[11px] text-[#98A2B3]" title={client.formula_notes || 'No formula notes recorded'}>{client.formula_notes || 'No formula notes recorded'}</p>
                          </div>
                        </div>
                      </td>
                      <td className="px-3 py-3 text-center"><span className="inline-flex min-w-9 justify-center rounded-lg bg-[#F4F7FC] px-2.5 py-1.5 text-sm font-bold tabular-ksh text-[#14213D]">{client.visit_count}</span></td>
                      <td className="px-3 py-3 text-center"><span className="inline-flex min-w-9 justify-center rounded-lg bg-[#F3E8FF] px-2.5 py-1.5 text-sm font-bold tabular-ksh text-[#6D28D9]">{points}</span></td>
                      <td className="px-3 py-3">
                        {pref ? (
                          <div className="flex items-center gap-2"><StylistAvatar src={pref.avatar_url} name={pref.name} size="sm" /><span className="max-w-32 truncate text-xs font-medium text-[#344054]">{pref.name}</span></div>
                        ) : <span className="text-xs text-[#667085]">Any stylist</span>}
                      </td>
                      {showFinancials && <td className="whitespace-nowrap px-3 py-3 text-right text-xs font-semibold tabular-ksh text-[#344054]">{formatKsh(client.total_spent_ksh)}</td>}
                      <td className="px-5 py-3">
                        <div className="flex items-center justify-end gap-2">
                          <button type="button" disabled={loyaltyBusy === client.id || points <= 0} onClick={() => void changeLoyalty(client, -1)} title="Remove one loyalty point" aria-label={'Remove one loyalty point from ' + client.name} className="inline-flex h-9 items-center gap-1 rounded-lg border border-[#E1E7F0] px-2.5 text-xs font-semibold text-[#667085] transition-colors hover:bg-[#F4F7FC] disabled:cursor-not-allowed disabled:opacity-40"><Minus className="h-3.5 w-3.5" />1</button>
                          <button type="button" onClick={() => openEditModal(client)} className="h-9 rounded-lg border border-[#E1E7F0] px-3 text-xs font-semibold text-[#14213D] transition-colors hover:bg-[#F4F7FC]">Edit</button>
                          <button type="button" onClick={() => onOpenPosForClient(client.id)} className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-[#EDE9FE] px-3 text-xs font-semibold text-[#6D28D9] transition-colors hover:bg-[#DDD6FE]"><ShoppingBag className="h-3.5 w-3.5" />POS</button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="border-t border-[#E1E7F0] px-5 py-2.5 text-[11px] text-[#667085]">Search by name, phone, or formula note to find a client quickly.</div>
        </section>
      )}

      {/* Client Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-[#071426]/50 flex items-center justify-center p-4">
          <div className="salon-sheet rounded-2xl w-full max-w-lg p-6 space-y-5">
            <div className="flex items-center justify-between border-b border-[#E1E7F0] pb-4">
              <h2 className="font-serif-editorial text-2xl font-semibold text-[#14213D]">
                {editingClient ? 'Edit Client Profile' : 'New Client Profile'}
              </h2>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                aria-label="Close client modal"
                className="h-10 w-10 rounded-lg flex items-center justify-center text-[#667085] hover:bg-[#F1F4F9]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {formError && (
              <p className="text-xs font-semibold text-[#B91C1C] bg-[#FEF2F2] border border-[#FECACA] rounded-lg p-3">
                {formError}
              </p>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                  Full Name
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => { setName(e.target.value); setSelectedExistingClient(null); }}
                  required
                  className="salon-input w-full px-3 text-sm text-[#14213D]"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                    Phone Number
                  </label>
                  <input
                    type="text"
                    value={phone}
                  onChange={(e) => { setPhone(e.target.value); setSelectedExistingClient(null); }}
                    placeholder="+254 7..."
                    required
                    className="salon-input w-full px-3 text-sm text-[#14213D] tabular-ksh"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                    Email
                  </label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="salon-input w-full px-3 text-sm text-[#14213D]"
                  />
                </div>
              </div>

              {!editingClient && matchingClients.length > 0 && <div className="-mt-2 rounded-lg border border-[#DDE6F1] bg-white p-2 shadow-sm"><p className="px-2 py-1 text-[10px] font-bold uppercase tracking-wide text-[#667085]">Possible existing clients</p>{matchingClients.map((client) => <button key={client.id} type="button" onClick={() => { setSelectedExistingClient(client); setName(client.name); setPhone(client.phone); setEmail(client.email); }} className="flex w-full items-center justify-between gap-3 rounded-md px-2 py-2 text-left hover:bg-[#F4F7FC]"><span className="min-w-0"><span className="block truncate text-xs font-semibold text-[#14213D]">{client.name}</span><span className="block text-[10px] text-[#667085]">{client.phone}</span></span><span className="shrink-0 text-[10px] font-semibold text-[#6D28D9]">{client.loyalty_points || 0} pts</span></button>)}</div>}
              {selectedExistingClient && <p className="-mt-2 rounded-lg bg-[#EFF6FF] p-2.5 text-xs font-medium text-[#0757D8]">Existing client selected. Continue to their sale to avoid creating a duplicate.</p>}

              <div>
                <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                  Preferred Stylist
                </label>
                <select
                  value={preferredStylistId}
                  onChange={(e) => setPreferredStylistId(e.target.value)}
                  className="salon-input w-full px-3 text-sm text-[#14213D]"
                >
                  <option value="">No Preference</option>
                  {stylists.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#344054] mb-1.5">
                  Color Formula & Care Notes
                </label>
                <textarea
                  rows={3}
                  value={formulaNotes}
                  onChange={(e) => setFormulaNotes(e.target.value)}
                  placeholder="Shade mix, heat limit, scalp sensitivity..."
                  className="w-full rounded-lg border border-[#E1E7F0] p-3 text-sm text-[#14213D] focus:outline-none focus:border-[#6D28D9]"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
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
                  {saving ? 'Saving...' : selectedExistingClient ? 'Use Existing Client' : 'Save Profile'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
