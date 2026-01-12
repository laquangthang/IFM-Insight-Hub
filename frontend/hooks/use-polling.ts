import { useState, useEffect } from 'react';
import axios from 'axios';

// Simple SWR-like polling hook
export function usePolling(url: string, interval: number = 2000) {
    const [data, setData] = useState<any>(null);
    const [error, setError] = useState<any>(null);
    const [loading, setLoading] = useState<boolean>(true);

    const fetchData = async () => {
        try {
            const response = await axios.get(url);
            setData(response.data);
            setError(null);
        } catch (err) {
            setError(err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData(); // Initial fetch
        const id = setInterval(fetchData, interval);
        return () => clearInterval(id);
    }, [url, interval]);

    return { data, error, loading, refetch: fetchData };
}
