import { useEffect, useState } from "react";
import { useSession } from "../context/Session";

export function useRemote(path, revision = 0) {
  const { api } = useSession();
  const [state, setState] = useState({ data: null, error: "", pending: true });
  useEffect(() => {
    const controller = new AbortController();
    setState((value) => ({ ...value, error: "", pending: true }));
    api(path, { signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted) setState({ data, error: "", pending: false });
      })
      .catch((error) => {
        if (!controller.signal.aborted)
          setState({ data: null, error: error.message, pending: false });
      });
    return () => controller.abort();
  }, [path, revision, api]);
  return state;
}
