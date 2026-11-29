import { useEffect, useState } from "react";
import { Badge, Stack, Text } from "@chakra-ui/react";

type TimerProps = {
  actual_start_time?: string | null;
  /** When true, the timer runs and shows elapsed time since actual_start_time */
  is_running: boolean;
  /** Callback called when staff clicks Complete — passes total elapsed seconds */
  onComplete?: (elapsedSeconds: number) => void;
};

export function ServiceTimer({ actual_start_time, is_running, onComplete }: TimerProps) {
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [isActive, setIsActive] = useState(false);

  // Start counting from actual_start_time when component mounts and is_running=true
  useEffect(() => {
    if (!actual_start_time || !is_running) {
      setIsActive(false);
      setElapsedSeconds(0);
      return;
    }
    setIsActive(true);
    const start = new Date(actual_start_time).getTime();
    const tick = () => {
      const now = Date.now();
      const diff = now - start;
      setElapsedSeconds(Math.max(0, Math.floor(diff / 1000)));
    };
    tick(); // immediate
    const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, [actual_start_time, is_running]);

  // onComplete: staff clicked Complete — pass total elapsed seconds
  useEffect(() => {
    if (!isActive && elapsedSeconds > 0 && onComplete) {
      onComplete(elapsedSeconds);
      setElapsedSeconds(0);
    }
  }, [isActive, elapsedSeconds, onComplete]);

  const minutes = Math.floor(elapsedSeconds / 60);
  const seconds = elapsedSeconds % 60;

  return (
    <Stack gap="1" align="center">
      <Text fontSize="xs" color="fg.muted">
        {isActive && actual_start_time ? `Running since ${new Date(actual_start_time).toLocaleTimeString()}` : null}
      </Text>
      <Badge
        fontSize="2xl"
        colorPalette="brand"
        minW="0"
        textTransform="uppercase"
        mb="1"
      >
        {minutes}:{seconds < 10 ? "0" : ""}{seconds}
      </Badge>
    </Stack>
  );
}