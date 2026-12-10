"use client";

import {
  createContext,
  use,
  useContext,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { browser } from "react-dom";
import {
  ApiError,
  approvePlanRequest,
  createCampaignRequest,
  draftPlan,
  fetchCampaigns,
  revisePlanRequest,
  toCampaign,
  updatePlanRequest,
  uploadReference,
  type ApiCampaign,
} from "@/lib/api";
import { sampleCampaigns } from "@/lib/campaigns";
import { buildSamplePlan } from "@/lib/plan";
import type { Campaign, CampaignDraft, CreativePlan } from "@/lib/types";

const STORAGE_KEY = "muse-studio-campaigns";
const sampleIds = new Set(sampleCampaigns.map((campaign) => campaign.id));

type StudioStore = {
  campaigns: Campaign[];
  persisted: boolean;
  ready: boolean;
  createCampaign: (draft: CampaignDraft, files: File[]) => Promise<string>;
  updatePlan: (id: string, plan: CreativePlan) => void;
  approvePlan: (id: string) => void;
  revisePlan: (id: string, note: string) => Promise<void>;
  reload: () => Promise<void>;
};

const StudioContext = createContext<StudioStore | null>(null);

function readStored(): Campaign[] | null {
  const raw = sessionStorage.getItem(STORAGE_KEY);
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as Campaign[];
    if (Array.isArray(parsed) && parsed.length > 0) return parsed;
  } catch {
    sessionStorage.removeItem(STORAGE_KEY);
  }
  return null;
}

export function StudioProvider({ children }: { children: ReactNode }) {
  // Session edits cannot match the server-rendered sample brief.
  use(browser("Campaign edits in this browser are stored for the session."));

  const [campaigns, setCampaigns] = useState<Campaign[]>(sampleCampaigns);
  const [persisted, setPersisted] = useState(false);
  const [ready, setReady] = useState(false);
  const campaignsRef = useRef(campaigns);
  const persistedRef = useRef(false);
  const dirty = useRef(new Set<string>());
  const revision = useRef(new Map<string, number>());
  const timers = useRef(new Map<string, ReturnType<typeof setTimeout>>());
  const chains = useRef(new Map<string, Promise<void>>());

  const commit = useCallback((next: Campaign[]) => {
    campaignsRef.current = next;
    setCampaigns(next);
  }, []);

  const mergeRemote = useCallback((rows: ApiCampaign[]) => {
    persistedRef.current = true;
    setPersisted(true);
    const remote = rows.map(toCampaign);
    const remoteIds = new Set(remote.map((item) => item.id));
    const kept = campaignsRef.current.filter((item) => {
      if (remoteIds.has(item.id)) return dirty.current.has(item.id);
      return !sampleIds.has(item.id);
    });
    const keptIds = new Set(kept.map((item) => item.id));
    commit([...kept, ...remote.filter((item) => !keptIds.has(item.id))]);
  }, [commit]);

  function enqueue(id: string, task: () => Promise<void>) {
    const previous = chains.current.get(id) ?? Promise.resolve();
    const run = previous.then(task, task);
    chains.current.set(
      id,
      run.then(
        () => undefined,
        () => undefined,
      ),
    );
  }

  useEffect(() => {
    let cancel = false;
    fetchCampaigns()
      .then((rows) => {
        if (cancel) return;
        sessionStorage.removeItem(STORAGE_KEY);
        mergeRemote(rows);
        setReady(true);
      })
      .catch(() => {
        if (cancel) return;
        const stored = readStored();
        if (stored) commit(stored);
        setReady(true);
      });
    return () => {
      cancel = true;
    };
  }, [commit, mergeRemote]);

  useEffect(() => {
    if (!ready || persisted) return;
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(campaigns));
  }, [campaigns, persisted, ready]);

  const store = useMemo<StudioStore>(
    () => ({
      campaigns,
      persisted,
      ready,
      async createCampaign(draft, files) {
        const referenceNames = files.map((file) => file.name);
        const withFiles = { ...draft, referenceNames };
        let serverId: string | null = null;
        try {
          const created = await createCampaignRequest(withFiles);
          serverId = created.id;
          const localPlan = buildSamplePlan(withFiles);
          persistedRef.current = true;
          setPersisted(true);
          commit([
            {
              ...toCampaign(created),
              plan: localPlan,
              referenceNames,
              status: "awaiting_approval",
            },
            ...campaignsRef.current.filter((item) => item.id !== created.id),
          ]);
          let rejected = false;
          for (const file of files) {
            try {
              await uploadReference(created.id, file);
            } catch {
              rejected = true;
            }
          }
          const saved = await draftPlan(created.id);
          commit([
            toCampaign(saved),
            ...campaignsRef.current.filter((item) => item.id !== saved.id),
          ]);
          if (rejected) {
            throw new Error(
              "The brief was saved, but a reference image was rejected. Open it from the studio instead of submitting again.",
            );
          }
          return saved.id;
        } catch (error) {
          if (serverId) {
            if (error instanceof Error && error.message.startsWith("The brief was saved")) {
              throw error;
            }
            throw new Error(
              error instanceof ApiError
                ? error.message
                : "The brief was saved, but the studio could not finish saving the direction. Open it from the studio instead of submitting again.",
            );
          }
          if (error instanceof ApiError && error.status < 500) throw error;
          const id = crypto.randomUUID();
          const now = new Date().toISOString();
          commit([
            {
              ...withFiles,
              id,
              status: "awaiting_approval",
              updatedAt: now,
              assets: [],
              plan: buildSamplePlan(withFiles),
              activity: [
                {
                  at: now,
                  text: "Sample creative direction drafted in this browser.",
                },
              ],
            },
            ...campaignsRef.current,
          ]);
          return id;
        }
      },
      updatePlan(id, plan) {
        const now = new Date().toISOString();
        const nextPlan: CreativePlan = {
          ...plan,
          status: "pending_approval",
        };
        commit(
          campaignsRef.current.map((campaign) =>
            campaign.id === id
              ? {
                  ...campaign,
                  plan: nextPlan,
                  status: "awaiting_approval" as const,
                  updatedAt: now,
                }
              : campaign,
          ),
        );
        dirty.current.add(id);
        if (!persistedRef.current || !plan.id) return;
        const existing = timers.current.get(id);
        if (existing) clearTimeout(existing);
        const rev = (revision.current.get(id) ?? 0) + 1;
        revision.current.set(id, rev);
        timers.current.set(
          id,
          setTimeout(() => {
            timers.current.delete(id);
            enqueue(id, async () => {
              const latest = campaignsRef.current.find((item) => item.id === id);
              if (!latest?.plan.id) return;
              const saved = await updatePlanRequest(latest.plan.id, latest.plan);
              if (revision.current.get(id) !== rev) return;
              const mapped = toCampaign(saved);
              dirty.current.delete(id);
              commit(campaignsRef.current.map((item) => (item.id === id ? mapped : item)));
            });
          }, 400),
        );
      },
      approvePlan(id) {
        const current = campaignsRef.current.find((item) => item.id === id);
        if (!current) return;
        const now = new Date().toISOString();
        commit(
          campaignsRef.current.map((campaign) =>
            campaign.id === id
              ? {
                  ...campaign,
                  status: "ready" as const,
                  updatedAt: now,
                  plan: { ...campaign.plan, status: "approved" as const },
                  activity: [
                    {
                      at: now,
                      text: "Plan approved. No generation job was created.",
                    },
                    ...campaign.activity,
                  ],
                }
              : campaign,
          ),
        );
        dirty.current.add(id);
        const planId = current.plan.id;
        if (!persistedRef.current || !planId) return;
        const pending = timers.current.get(id);
        if (pending) clearTimeout(pending);
        timers.current.delete(id);
        const rev = (revision.current.get(id) ?? 0) + 1;
        revision.current.set(id, rev);
        enqueue(id, async () => {
          const latest = campaignsRef.current.find((item) => item.id === id);
          if (!latest?.plan.id) return;
          await updatePlanRequest(latest.plan.id, latest.plan);
          const saved = await approvePlanRequest(latest.plan.id);
          if (revision.current.get(id) !== rev) return;
          const mapped = toCampaign(saved);
          dirty.current.delete(id);
          commit(campaignsRef.current.map((item) => (item.id === id ? mapped : item)));
        });
      },
      async revisePlan(id, note) {
        const current = campaignsRef.current.find((item) => item.id === id);
        if (!current?.plan.id) return;
        const saved = await revisePlanRequest(current.plan.id, note);
        dirty.current.delete(id);
        const mapped = toCampaign(saved);
        commit(campaignsRef.current.map((item) => (item.id === id ? mapped : item)));
      },
      async reload() {
        if (!persistedRef.current) return;
        mergeRemote(await fetchCampaigns());
      },
    }),
    [campaigns, persisted, ready, commit, mergeRemote],
  );

  return <StudioContext.Provider value={store}>{children}</StudioContext.Provider>;
}

export function useStudio() {
  const store = useContext(StudioContext);
  if (!store) {
    throw new Error("useStudio must be used within StudioProvider");
  }
  return store;
}
