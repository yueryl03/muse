import {
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type PointerEvent,
} from "react";
import Image from "next/image";
import { Move, RotateCcw } from "lucide-react";
import { previewLayers, type Layer } from "@/lib/api";
import styles from "./layer-stack-view.module.css";

const initialAngle = { yaw: 46, pitch: 10 };
const initialSpacing = 76;

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}

type RasterProps = {
  assetId: string;
  originalLayers: Layer[];
  index: number;
  color: Layer["color"];
  texture: Layer["texture"];
};

// Only request a new raster when the pixels of this particular plane change.
function LayerRaster({
  assetId,
  originalLayers,
  index,
  color,
  texture,
}: RasterProps) {
  const [url, setUrl] = useState("");
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const layers = originalLayers.map((item, i) =>
          i === index ? { ...item, color, texture } : item,
        );
        const blob = await previewLayers(
          assetId,
          layers,
          index,
          controller.signal,
        );
        if (controller.signal.aborted) return;
        setUrl(URL.createObjectURL(blob));
        setError(false);
      } catch {
        if (!controller.signal.aborted) setError(true);
      }
    }, 100);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [assetId, originalLayers, index, color, texture, attempt]);

  useEffect(
    () => () => {
      if (url) URL.revokeObjectURL(url);
    },
    [url],
  );

  return (
    <>
      {url && (
        <Image
          alt=""
          src={url}
          fill
          unoptimized
          draggable={false}
          className={styles.raster}
        />
      )}
      {error ? (
        <button
          type="button"
          className={styles.retry}
          onClick={() => setAttempt(attempt + 1)}
        >
          Retry {originalLayers[index].name} preview
        </button>
      ) : (
        !url && <span className={styles.loading}>Loading…</span>
      )}
    </>
  );
}

export function LayerStackView({
  assetId,
  originalLayers,
  layers,
  selected,
  onSelect,
  ratio,
}: {
  assetId: string;
  originalLayers: Layer[];
  layers: Layer[];
  selected: number;
  onSelect: (index: number) => void;
  ratio: number;
}) {
  const [angle, setAngle] = useState(initialAngle);
  const [spacing, setSpacing] = useState(initialSpacing);
  const drag = useRef<{
    id: number;
    x: number;
    y: number;
    yaw: number;
    pitch: number;
  } | null>(null);
  const moved = useRef(false);

  function start(event: PointerEvent<HTMLDivElement>) {
    if (!event.isPrimary || event.button !== 0) return;
    moved.current = false;
    drag.current = {
      id: event.pointerId,
      x: event.clientX,
      y: event.clientY,
      ...angle,
    };
    const target = event.target as Element;
    target.setPointerCapture(event.pointerId);
  }

  function rotate(event: PointerEvent<HTMLDivElement>) {
    const origin = drag.current;
    if (!origin || origin.id !== event.pointerId) return;
    const dx = event.clientX - origin.x;
    const dy = event.clientY - origin.y;
    if (!moved.current && Math.hypot(dx, dy) < 4) return;
    moved.current = true;
    setAngle({
      yaw: clamp(origin.yaw + dx * 0.32, -72, 72),
      pitch: clamp(origin.pitch - dy * 0.28, -25, 25),
    });
  }

  function end(event: PointerEvent<HTMLDivElement>) {
    if (drag.current?.id === event.pointerId) drag.current = null;
  }

  function rotateWithKeys(event: KeyboardEvent<HTMLDivElement>) {
    const step = event.shiftKey ? 15 : 5;
    const offsets: Record<string, [number, number]> = {
      ArrowLeft: [-step, 0],
      ArrowRight: [step, 0],
      ArrowUp: [0, step],
      ArrowDown: [0, -step],
    };
    const offset = offsets[event.key];
    if (!offset) return;
    event.preventDefault();
    setAngle((current) => ({
      yaw: clamp(current.yaw + offset[0], -72, 72),
      pitch: clamp(current.pitch + offset[1], -25, 25),
    }));
  }

  const anyVisible = layers.some((layer) => layer.visible);
  return (
    <div className={styles.viewer}>
      <div
        role="group"
        tabIndex={0}
        aria-label="3D layer stack. Drag or use arrow keys to rotate."
        className={styles.stage}
        onPointerDown={start}
        onPointerMove={rotate}
        onPointerUp={end}
        onPointerCancel={end}
        onLostPointerCapture={end}
        onKeyDown={rotateWithKeys}
      >
        <span className={styles.hint} aria-hidden="true">
          <Move size={14} /> Drag to rotate
        </span>
        {anyVisible ? (
          <div className={styles.camera}>
            <div
              className={styles.stack}
              data-joined={spacing === 0}
              style={{
                aspectRatio: ratio,
                width: `min(51cqw, ${ratio * 56}cqh)`,
                transform: `rotateX(${angle.pitch}deg) rotateY(${angle.yaw}deg)`,
              }}
            >
              {layers.map((layer, index) => {
                if (!layer.visible) return null;
                const position = index / Math.max(1, layers.length - 1) - 0.5;
                return (
                  <div
                    key={index}
                    className={styles.plane}
                    data-selected={index === selected}
                    style={{
                      transform: `translateZ(${position * spacing}cqmin)`,
                    }}
                  >
                    <LayerRaster
                      assetId={assetId}
                      originalLayers={originalLayers}
                      index={index}
                      color={layer.color}
                      texture={layer.texture}
                    />
                    <button
                      type="button"
                      className={styles.selectPlane}
                      aria-label={`Select ${layer.name} in 3D`}
                      aria-pressed={selected === index}
                      onClick={(event) => {
                        if (event.detail === 0 || !moved.current)
                          onSelect(index);
                      }}
                    >
                      <span className={styles.tag}>{layer.name}</span>
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        ) : (
          <p className={styles.empty}>
            All layers are hidden. Show a layer to see it here.
          </p>
        )}
      </div>
      <div className={styles.controls}>
        <label className={styles.spacing}>
          Layer spacing
          <input
            aria-label="Layer spacing"
            type="range"
            min={0}
            max={100}
            value={spacing}
            aria-valuetext={`${spacing}%`}
            onChange={(event) => setSpacing(Number(event.target.value))}
          />
          <output>{spacing}%</output>
        </label>
        <button
          type="button"
          className={styles.reset}
          aria-label="Reset 3D view"
          title="Reset 3D view"
          onClick={() => {
            setAngle(initialAngle);
            setSpacing(initialSpacing);
          }}
        >
          <RotateCcw size={15} /> Reset
        </button>
      </div>
    </div>
  );
}
