import { useEffect, useState } from "react";
import { supabase } from "@/integrations/supabase/client";

export interface InstituteSettings {
  id: string;
  institute_name: string;
  institute_logo_url: string | null;
  institute_email: string | null;
  institute_phone: string | null;
  institute_address: string | null;
}

const fallback: InstituteSettings = {
  id: "",
  institute_name: "Bubblebytez Academy",
  institute_logo_url: null,
  institute_email: null,
  institute_phone: null,
  institute_address: null,
};

export function useInstituteSettings() {
  const [settings, setSettings] = useState<InstituteSettings>(fallback);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    supabase
      .from("institute_settings")
      .select("*")
      .limit(1)
      .single()
      .then(({ data }) => {
        if (data) setSettings(data as unknown as InstituteSettings);
        setLoading(false);
      });
  }, []);

  return { settings, loading, refetch: () => {
    supabase
      .from("institute_settings")
      .select("*")
      .limit(1)
      .single()
      .then(({ data }) => {
        if (data) setSettings(data as unknown as InstituteSettings);
      });
  }};
}
