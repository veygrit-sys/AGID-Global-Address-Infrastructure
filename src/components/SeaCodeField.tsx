import React from 'react';
import { selectSeaCode, type SeaReference } from '../lib/seaReference';

interface Props {
  reference: SeaReference;
  locale: string;
  onChange: (value: SeaReference) => void;
}

export function SeaCodeField({ reference, locale, onChange }: Props) {
  const japanese = locale.startsWith('ja');
  const { candidates, seaCode } = reference;
  if (!candidates.length) {
    return <span className="block text-xs text-slate-600">{japanese ? '海コード未特定' : 'No matching sea code'}</span>;
  }
  if (candidates.length === 1 && seaCode) {
    return <span className="block text-xs font-medium text-blue-800">{candidates[0].name}</span>;
  }
  return (
    <label className="flex flex-wrap items-center gap-1 text-xs text-slate-700">
      {japanese ? '海コード' : 'Sea code'}
      <select
        className="max-w-full rounded border border-slate-300 bg-white px-2 py-1 text-slate-900"
        value={seaCode ?? ''}
        onChange={event => {
          const selected = selectSeaCode(reference, event.target.value || null);
          if (selected) onChange(selected);
        }}
      >
        <option value="">{japanese ? '位置のみ' : 'Position only'}</option>
        {candidates.map(({ code, name }) => <option key={code} value={code}>{code} · {name}</option>)}
      </select>
    </label>
  );
}
