import type { Patient } from "@/api/storage";
import { useWorkspace } from "./-context";
import { Input } from "./-components";

export default function PatientInput() {
  const { dispatch, prescription } = useWorkspace();
  const patient =
    prescription === null ? null : prescription["Patient-Details"];

  function update<K extends keyof Patient>(key: K, value: Patient[K]) {
    if (prescription === null) {
      throw new Error(
        "Cannot update patient when the first prescription is loading.",
      );
    }

    dispatch({
      type: "UPDATE",
      prescription: {
        ...prescription,
        "Patient-Details": {
          ...prescription["Patient-Details"],
          [key]: value,
        },
      },
    });
  }

  return (
    <div className="flex gap-6">
      <Input
        className="basis-2/5"
        label="Patient First Name"
        value={patient?.["First-Name"]}
        required
        onChange={(e) => {
          update("First-Name", e.target.value);
        }}
      />
      <Input
        className="basis-2/5"
        label="Patient Last Name"
        value={patient?.["Last-Name"]}
        required
        onChange={(e) => {
          update("Last-Name", e.target.value);
        }}
      />
      <Input
        className="basis-1/5"
        label="PHN"
        value={patient?.PHN}
        onChange={(e) => {
          update("PHN", e.target.value);
        }}
      />
    </div>
  );
}
