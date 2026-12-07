import { useEffect, useState, type FormEvent } from 'react';
import { CheckCircle2, UserRound } from 'lucide-react';
import type { StaffUser } from '../types';
import { salonApi } from '../api/client';
import { ProfileImagePicker } from './ProfileImagePicker';

interface AdminProfileViewProps {
  user: StaffUser;
  onProfileUpdated: (user: StaffUser) => void;
}

export function AdminProfileView({ user, onProfileUpdated }: AdminProfileViewProps) {
  const [name, setName] = useState(user.name);
  const [email, setEmail] = useState(user.email);
  const [phone, setPhone] = useState(user.phone ?? '');
  const [avatarUrl, setAvatarUrl] = useState(user.avatar_url ?? '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    setName(user.name);
    setEmail(user.email);
    setPhone(user.phone ?? '');
    setAvatarUrl(user.avatar_url ?? '');
  }, [user.name, user.email, user.phone, user.avatar_url]);

  const saveProfile = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    setNotice('');
    try {
      const { user: updatedUser } = await salonApi.updateProfile({
        name,
        email,
        phone,
        avatar_url: avatarUrl,
      });
      onProfileUpdated(updatedUser);
      setName(updatedUser.name);
      setEmail(updatedUser.email);
      setPhone(updatedUser.phone ?? '');
      setAvatarUrl(updatedUser.avatar_url ?? '');
      setNotice('Your profile was saved.');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to save your profile.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5">
      <header>
        <p className="mb-1 text-[10px] font-bold uppercase tracking-[0.2em] text-[#2563EB]">Account</p>
        <h1 className="font-sans text-2xl font-bold tracking-tight text-[#14213D] sm:text-3xl">My Profile</h1>
        <p className="mt-1 text-sm text-[#667085]">Update the personal details shown to your salon team.</p>
      </header>

      <form onSubmit={(event) => void saveProfile(event)} className="salon-card max-w-3xl space-y-5 rounded-2xl p-5 sm:p-6">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#E8F1FF] text-[#0B5ED7]">
            <UserRound className="h-5 w-5" />
          </span>
          <div>
            <h2 className="text-sm font-bold text-[#14213D]">Personal details</h2>
            <p className="mt-0.5 text-xs text-[#667085]">
              {user.role === 'superadmin' ? 'Superadmin' : 'Administrator'} · Username @{user.username}
            </p>
          </div>
        </div>

        <ProfileImagePicker name={name || user.name} value={avatarUrl} onChange={setAvatarUrl} />

        <div className="grid gap-4 sm:grid-cols-2">
          <label className="space-y-1.5 text-xs font-semibold text-[#475467]">
            Full name
            <input value={name} onChange={(event) => setName(event.target.value)} maxLength={120} required className="salon-input w-full px-3 text-sm font-normal text-[#14213D]" />
          </label>
          <label className="space-y-1.5 text-xs font-semibold text-[#475467]">
            Email address
            <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} maxLength={254} required className="salon-input w-full px-3 text-sm font-normal text-[#14213D]" />
          </label>
          <label className="space-y-1.5 text-xs font-semibold text-[#475467] sm:col-span-2">
            Phone number
            <input type="tel" value={phone} onChange={(event) => setPhone(event.target.value)} maxLength={40} className="salon-input w-full px-3 text-sm font-normal text-[#14213D]" />
          </label>
        </div>

        {error && <p role="alert" className="text-xs font-semibold text-red-700">{error}</p>}
        {notice && <p role="status" className="flex items-center gap-2 text-xs font-semibold text-green-700"><CheckCircle2 className="h-4 w-4" />{notice}</p>}

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E1E7F0] pt-4">
          <p className="text-[11px] text-[#667085]">Your username cannot be changed here.</p>
          <button type="submit" disabled={saving} className="inline-flex h-10 items-center justify-center rounded-lg bg-[#0D6EFD] px-4 text-xs font-bold text-white hover:bg-[#0B5ED7] disabled:opacity-60">
            {saving ? 'Saving…' : 'Save profile'}
          </button>
        </div>
      </form>
    </div>
  );
}
