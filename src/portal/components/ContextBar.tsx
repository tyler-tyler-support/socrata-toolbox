import { TextField } from '@popup/components/ui/TextField';
import { useAppDispatch, useAppSelector } from '../hooks';
import { setContext } from '../store/portalSlice';

/** Shared domain + dataset 4x4: prefills every endpoint form and `--domain`. Not a secret; never sent anywhere but to run requests. */
export function ContextBar() {
  const dispatch = useAppDispatch();
  const { domain, fourByFour } = useAppSelector((s) => s.portal.context);
  return (
    <div className="flex items-center gap-2">
      <TextField hostClassName="w-52" aria-label="Context domain" placeholder="domain: data.example.gov" value={domain} onChange={(e) => dispatch(setContext({ domain: e.target.value.trim() }))} />
      <TextField hostClassName="w-32" aria-label="Context 4x4" placeholder="4x4: abcd-1234" value={fourByFour} onChange={(e) => dispatch(setContext({ fourByFour: e.target.value.trim() }))} />
    </div>
  );
}
