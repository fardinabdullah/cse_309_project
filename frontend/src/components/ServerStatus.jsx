import { useEffect, useState } from 'react';
import api from '../api/client';

// The free server sleeps after 15 idle minutes and takes up to a minute to wake.
// Wake it as soon as the page opens, and say so if it is slow.
function ServerStatus() {
    const [state, setState] = useState('checking');

    useEffect(() => {
        let cancelled = false;
        const slow = setTimeout(() => !cancelled && setState('waking'), 2500);

        const check = async (attempt) => {
            try {
                await api.get('/health', { timeout: 70000 });
                if (!cancelled) setState('ready');
            } catch {
                if (cancelled) return;
                if (attempt < 2) check(attempt + 1);
                else setState('down');
            } finally {
                clearTimeout(slow);
            }
        };

        check(0);
        return () => { cancelled = true; clearTimeout(slow); };
    }, []);

    if (state === 'waking') {
        return (
            <div className="server-banner" role="status">
                <span className="server-dot" /> Waking the server up. Free hosting sleeps when no one
                is using it, so this can take up to a minute.
            </div>
        );
    }
    if (state === 'down') {
        return (
            <div className="server-banner down" role="alert">
                The server isn't responding right now. Please try again in a few minutes.
            </div>
        );
    }
    return null;
}

export default ServerStatus;
