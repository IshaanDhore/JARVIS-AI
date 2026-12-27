import { useEffect, useState, useRef, useCallback } from 'react';

type WSMessage = { type: string; [key: string]: any };

export function useWebSocket(url: string, token: string | null) {
  const [isConnected, setIsConnected] = useState(false);
  const [isOffline, setIsOffline] = useState(false);
  const [lastEvent, setLastEvent] = useState<WSMessage | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const tokenRef = useRef(token);
  const reconnectTimeoutRef = useRef<number | null>(null);
  const listenersRef = useRef<Map<string, (data: any) => void>>(new Map());

  tokenRef.current = token;

  const send = useCallback(
    (data: object) => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify(data));
      }
    },
    [],
  );

  const on = useCallback((eventType: string, cb: (data: any) => void) => {
    listenersRef.current.set(eventType, cb);
  }, []);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    if (!tokenRef.current) return;

    try {
      const ws = new WebSocket(`${url}?token=${encodeURIComponent(tokenRef.current)}`);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        setIsOffline(false);
      };

      ws.onmessage = (ev) => {
        try {
          const data: WSMessage = JSON.parse(ev.data);
          setLastEvent(data);
          const cb = listenersRef.current.get(data.type);
          if (cb) cb(data);
        } catch {
          // ignore malformed
        }
      };

      ws.onclose = () => {
        setIsConnected(false);
        setIsOffline(true);
        wsRef.current = null;
        reconnectTimeoutRef.current = window.setTimeout(connect, 3000);
      };

      ws.onerror = () => {
        setIsOffline(true);
        ws.close();
      };
    } catch {
      setIsOffline(true);
    }
  }, [url, token]);

  useEffect(() => {
    connect();
    return () => {
      if (reconnectTimeoutRef.current) window.clearTimeout(reconnectTimeoutRef.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, [connect]);

  return { isConnected, isOffline, lastEvent, send, on };
}
