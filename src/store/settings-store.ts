import {
  MedicineStatus,
  MedicineStatusSchema,
  AdjudicationDecision,
  AdjudicationDecisionSchema,
} from "@/api/storage";
import { create } from "zustand";
import { z } from "zod";
import { load, type Store } from "@tauri-apps/plugin-store";
import { info } from "@tauri-apps/plugin-log";

const SettingsStoreSchema = z.object({
  deleteInbound: z.boolean(),
  medicineStatus: MedicineStatusSchema,
  adjudicationDecision: AdjudicationDecisionSchema,
});

type SettingsStore = z.infer<typeof SettingsStoreSchema>;

interface SettingState extends SettingsStore {
  load: () => Promise<void>;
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
  deleteInbound: false,
  medicineStatus: MedicineStatusSchema.options[0],
  adjudicationDecision: AdjudicationDecisionSchema.options[0],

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

  /**
   * Updates the specified key in the settings store with the provided value.
   * Persists the updated settings to the storage.
   *
   * @param key - The key of the setting to update.
   * @param value - The new value to assign to the specified setting key.
   */
  async update(updates: Partial<SettingsStore>) {
    const store = await getStore();
    const newSettings = { ...get(), updates };

    set(newSettings);
    await store.set("store", newSettings);

    info("Saving settings store...");
    await store.save();
  },
}));

await useSettingsStore.getState().load();
