import { useAuthStore } from "@/stores/auth";
import { useMemo, useState } from "react";
import { useWorkspace } from "./-context";
import type { Doctor } from "@/api/storage";
import {
  search as searchDoctors,
  type SearchResult as DoctorSearchResult,
} from "@/api/doctor";
import { toast } from "sonner";
import { AutocompleteInput } from "./-components";

const SEARCH_MIN_LENGTH = 3;

export function DoctorInput() {
  const user = useAuthStore((state) => state.user);
  const { state, dispatch, prescription } = useWorkspace();
  const doctor = prescription === null ? null : prescription["Doctor-Details"];

  const [searchResults, setSearchResults] = useState<DoctorSearchResult>([]);

  const firstNameChoices = useMemo(
    () =>
      searchResults.map((r) => ({
        label: `${r.firstName} ${r.lastName}`,
        value: r.firstName,
        similarity: r.similarity,
      })),
    [searchResults],
  );

  const lastNameChoices = useMemo(
    () =>
      searchResults.map((r) => ({
        label: `${r.firstName} ${r.lastName}`,
        value: r.lastName,
        similarity: r.similarity,
      })),
    [searchResults],
  );

  function update<K extends keyof Doctor>(key: K, value: Doctor[K]) {
    if (prescription === null) {
      throw new Error(
        "Cannot update doctor when the first prescription is loading.",
      );
    }
    dispatch({
      type: "UPDATE",
      prescription: {
        ...state.prescriptions[state.currentIndex],
        "Doctor-Details": {
          ...state.prescriptions[state.currentIndex]["Doctor-Details"],
          [key]: value,
        },
      },
    });
  }

  async function search() {
    if (!user) {
      throw new Error("Cannot search doctors when not logged in.");
    }

    if (!doctor) {
      throw new Error(
        "Cannot search doctor when the first prescription is loading.",
      );
    }

    try {
      const results = await searchDoctors(
        user,
        `${doctor["First-Name"]} ${doctor["Last-Name"]}`.trim(),
        {
          limit: 10,
        },
      );
      setSearchResults(results);
    } catch (e) {
      toast.error("Something went wrong while searching doctors.");
      throw e;
    }
  }

  function onDoctorChoice(_: unknown, index: number) {
    if (prescription === null) {
      throw new Error(
        "Cannot select doctor when the first prescription is loading.",
      );
    }
    const result = searchResults[index];

    dispatch({
      type: "UPDATE",
      prescription: {
        ...prescription,
        "Doctor-Details": {
          ...state.prescriptions[state.currentIndex]["Doctor-Details"],
          "First-Name": result.firstName,
          "Last-Name": result.lastName,
          Similarity: result.similarity,
        },
      },
    });
  }

  return (
    <div className="flex gap-6">
      <div className="flex w-full items-center gap-2 text-nowrap">
        <span>Doctor First Name</span>
        <AutocompleteInput
          value={doctor?.["First-Name"]}
          required
          choices={firstNameChoices}
          similarity={doctor?.Similarity || 0}
          onFocus={async () => {
            if (!doctor || doctor["First-Name"].length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search();
          }}
          onChange={async (e) => {
            update("First-Name", e.target.value);

            if (e.target.value.length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search();
          }}
          onChoice={onDoctorChoice}
        />
      </div>

      <div className="flex w-full items-center gap-2 text-nowrap">
        <span>Doctor Last Name</span>
        <AutocompleteInput
          value={doctor?.["Last-Name"]}
          required
          choices={lastNameChoices}
          similarity={doctor?.Similarity || 0}
          onFocus={async () => {
            if (!doctor || doctor["Last-Name"].length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search();
          }}
          onChange={async (e) => {
            update("Last-Name", e.target.value);

            if (e.target.value.length < SEARCH_MIN_LENGTH) {
              return;
            }

            await search();
          }}
          onChoice={onDoctorChoice}
        />
      </div>
    </div>
  );
}
