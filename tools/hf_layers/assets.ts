export const url = (src: string | undefined, _pid: string): string => (src ? (window as any).__layerData.assets[src] || src : '');
