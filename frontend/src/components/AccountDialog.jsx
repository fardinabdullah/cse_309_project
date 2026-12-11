import { useEffect, useState } from 'react';
import { changePassword, deleteAccount, getMe } from '../api/authApi';
import { errorMessage } from '../api/client';
import { Dialog } from './papers/PaperDialogs';

function AccountDialog({ onClose, onDeleted }) {
    const [account, setAccount] = useState(null);
    const [error, setError] = useState('');
    const [passwords, setPasswords] = useState({ current: '', next: '', repeat: '' });
    const [passwordMessage, setPasswordMessage] = useState('');
    const [deletePassword, setDeletePassword] = useState('');
    const [deleteError, setDeleteError] = useState('');
    const [busy, setBusy] = useState(false);

    useEffect(() => {
        getMe().then(setAccount).catch((err) => setError(errorMessage(err, 'Could not load your account')));
    }, []);

    const change = (e) => setPasswords({ ...passwords, [e.target.name]: e.target.value });

    const savePassword = async (e) => {
        e.preventDefault();
        setPasswordMessage('');
        if (passwords.next !== passwords.repeat) {
            setPasswordMessage('The new passwords do not match.');
            return;
        }
        setBusy(true);
        try {
            await changePassword(passwords.current, passwords.next);
            setPasswords({ current: '', next: '', repeat: '' });
            setPasswordMessage('Password changed.');
        } catch (err) {
            setPasswordMessage(errorMessage(err, 'Could not change the password'));
        } finally {
            setBusy(false);
        }
    };

    const removeAccount = async (e) => {
        e.preventDefault();
        if (!window.confirm('Delete your account, all workspaces, papers, notes and files? This cannot be undone.')) {
            return;
        }
        setBusy(true);
        setDeleteError('');
        try {
            await deleteAccount(deletePassword);
            onDeleted();
        } catch (err) {
            setDeleteError(errorMessage(err, 'Could not delete the account'));
            setBusy(false);
        }
    };

    const storage = account?.storage;
    const percent = storage ? Math.min(100, (storage.used_mb / storage.quota_mb) * 100) : 0;

    return (
        <Dialog title="Your account" onClose={onClose}>
            {error && <div className="dialog-error">{error}</div>}
            {account && (
                <div className="account-summary">
                    <p><strong>{account.name}</strong></p>
                    <p>{account.email}</p>
                    <div className="storage-bar"><div style={{ width: `${percent}%` }} /></div>
                    <p className="dialog-hint">
                        {storage.used_mb} MB of {storage.quota_mb} MB used. Each file can be up to 15 MB.
                    </p>
                </div>
            )}

            <form className="dialog-form account-section" onSubmit={savePassword}>
                <h4>Change password</h4>
                <label>Current password
                    <input type="password" name="current" value={passwords.current} onChange={change}
                           autoComplete="current-password" required />
                </label>
                <div className="dialog-row">
                    <label>New password
                        <input type="password" name="next" value={passwords.next} onChange={change}
                               autoComplete="new-password" minLength={8} required />
                    </label>
                    <label>Repeat it
                        <input type="password" name="repeat" value={passwords.repeat} onChange={change}
                               autoComplete="new-password" minLength={8} required />
                    </label>
                </div>
                {passwordMessage && <p className="dialog-hint">{passwordMessage}</p>}
                <div className="dialog-actions">
                    <button type="submit" disabled={busy}>Change password</button>
                </div>
            </form>

            <form className="dialog-form account-section danger-zone" onSubmit={removeAccount}>
                <h4>Delete account</h4>
                <p className="dialog-hint">
                    Removes your account and everything in it: workspaces, papers, notes and files.
                </p>
                <label>Password
                    <input type="password" value={deletePassword} onChange={(e) => setDeletePassword(e.target.value)}
                           autoComplete="current-password" required />
                </label>
                {deleteError && <div className="dialog-error">{deleteError}</div>}
                <div className="dialog-actions">
                    <button type="submit" className="danger" disabled={busy || !deletePassword}>Delete my account</button>
                </div>
            </form>
        </Dialog>
    );
}

export default AccountDialog;
