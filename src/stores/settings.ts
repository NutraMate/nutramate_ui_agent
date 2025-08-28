import {
  MedicineStatusSchema,
  AdjudicationDecisionSchema,
  type AdjudicationDecision,
} from "@/api/storage";
import { create } from "zustand";
import { z } from "zod";
import { load, type Store } from "@tauri-apps/plugin-store";
import { info } from "@tauri-apps/plugin-log";

const DefaultValuesSchema = z.object({
  deleteInbound: z.boolean(),
  medicineStatus: MedicineStatusSchema,
  adjudicationDecision: AdjudicationDecisionSchema,
  continueOnFailure: z.boolean(),
});

type DefaultValues = z.infer<typeof DefaultValuesSchema>;

const SettingsStoreSchema = z.object({
  oldAdjudication: z.boolean(),
  selectedScannerIndex: z.number().nullable(),
  defaultValues: DefaultValuesSchema,
});

type SettingsStore = z.infer<typeof SettingsStoreSchema>;

interface SettingState extends SettingsStore {
  load: () => Promise<void>;
  updateOldAdjudication: (oldAdjudication: boolean) => Promise<void>;
  updateDefaultValues: (updates: Partial<DefaultValues>) => Promise<void>;
  update: (updates: Partial<SettingsStore>) => Promise<void>;
}

let store: Store | null = null;

async function getStore() {
  if (store === null) {
    store = await load("settings.json");
  }
  return store;
}

export const useSettingsStore = create<SettingState>((set, get) => ({
  oldAdjudication: false,
  selectedScannerIndex: null,
  defaultValues: {
    deleteInbound: false,
    medicineStatus: MedicineStatusSchema.options[0],
    adjudicationDecision: AdjudicationDecisionSchema.options[0],
    continueOnFailure: true,
  },

  /**
   * Loads the settings store from the disk.
   *
   * The store is loaded from the disk and the values are set in the state.
   * If the store does not exist, no action is taken.
   */
  async load() {
    info("Loading settings store...");

    const store = await getStore();
    const settings = await store.get<SettingsStore>("store");
    if (settings === undefined) {
      return;
    }

    set(settings);
  },

  async updateDefaultValues(updates: Partial<DefaultValues>) {
    await get().update({
      defaultValues: { ...get().defaultValues, ...updates },
    });
  },

  async updateOldAdjudication(value: boolean) {
    const adjudicationDecision: AdjudicationDecision = value
      ? "Fill Later"
      : "Finalize Work Order";

    await get().update({
      oldAdjudication: value,
      defaultValues: {
        ...get().defaultValues,
        adjudicationDecision,
      },
    });
  },

  /**
   * Updates the specified key in the settings store with the provided value.
   * Persists the updated settings to the storage.
   *
   * @param updates - Values to update
   */
  async update(updates: Partial<SettingsStore>) {
    const store = await getStore();
    const newSettings: SettingsStore = { ...get(), ...updates };

    set(newSettings);
    await store.set("store", newSettings);

    info("Saving settings store...");
    await store.save();
  },
}));

await useSettingsStore.getState().load();
