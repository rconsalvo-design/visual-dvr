declare module 'mobile-drag-drop' {
  interface PolyfillOptions {
    holdToDrag?: number;
    dragImageTranslateOverride?: (
      element: HTMLElement,
      coords: { offsetX: number; offsetY: number }
    ) => void;
    forceApply?: boolean;
    dragStartConditionOverride?: (event: TouchEvent) => boolean;
    tryFindDraggableTarget?: (event: TouchEvent) => HTMLElement | null;
  }

  export function polyfill(options?: PolyfillOptions): boolean;
}

declare module 'mobile-drag-drop/default.css';
