"use client";

import {
  createContext,
  use,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { browser } from "react-dom";
import { sampleCampaigns } from "@/lib/campaigns";
import { buildSamplePlan } from "@/lib/plan";
import type { Campaign, CampaignDraft, CreativePlan } from "@/lib/types";

const STORAGE_KEY = "muse-studio-campaigns";

type StudioStore = {
  campaigns: Campaign[];
  createCampaign: (draft: CampaignDraft) => string;
  updatePlan: (id: string, plan: CreativePlan) => void;
  approvePlan: (id: string) => void;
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

  const [campaigns, setCampaigns] = useState<Campaign[]>(
    () => readStored() ?? sampleCampaigns,
  );

  useEffect(() => {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(campaigns));
  }, [campaigns]);

  const store = useMemo<StudioStore>(
    () => ({
      campaigns,
      createCampaign(draft) {
        const id = crypto.randomUUID();
        const now = new Date().toISOString();
        const campaign: Campaign = {
          ...draft,
          id,
          status: "awaiting_approval",
          updatedAt: now,
          assets: [],
          plan: buildSamplePlan(draft),
          activity: [
            {
              at: now,
              text: "Sample creative direction drafted in this browser.",
            },
          ],
        };
        setCampaigns((current) => [campaign, ...current]);
        return id;
      },
      updatePlan(id, plan) {
        const now = new Date().toISOString();
        setCampaigns((current) =>
          current.map((campaign) =>
            campaign.id === id
              ? {
                  ...campaign,
                  plan: { ...plan, origin: "sample", status: "pending_approval" },
                  status: "awaiting_approval",
                  updatedAt: now,
                }
              : campaign,
          ),
        );
      },
      approvePlan(id) {
        const now = new Date().toISOString();
        setCampaigns((current) =>
          current.map((campaign) =>
            campaign.id === id
              ? {
                  ...campaign,
                  status: "ready",
                  updatedAt: now,
                  plan: { ...campaign.plan, status: "approved" },
                  activity: [
                    {
                      at: now,
                      text: "Plan approved in this browser. No generation job was created.",
                    },
                    ...campaign.activity,
                  ],
                }
              : campaign,
          ),
        );
      },
    }),
    [campaigns],
  );

  return (
    <StudioContext.Provider value={store}>{children}</StudioContext.Provider>
  );
}

export function useStudio() {
  const store = useContext(StudioContext);
  if (!store) {
    throw new Error("useStudio must be used within StudioProvider");
  }
  return store;
}
