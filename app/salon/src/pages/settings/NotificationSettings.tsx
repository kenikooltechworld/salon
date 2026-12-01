import { useCallback, useEffect, useState } from "react";
import { Box, Button, Card, Container, Flex, Heading, Skeleton, Stack, Switch, Table, Text } from "@chakra-ui/react";
import { useNavigate } from "react-router-dom";
import { LuArrowLeft, LuCheck } from "react-icons/lu";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { toaster } from "@/components/ui/toaster";
import { type NotificationChannel, type NotificationPreference } from "@/features/notifications";

export const NOTIFICATION_PREFERENCES_KEY = ["notification-preferences"] as const;

const DEFAULT_NOTIFICATION_TYPES: { id: string; label: string; description: string }[] = [
  {
    id: "new_appointment",
    label: "New Appointment",
    description: "When a new appointment is booked",
  },
  {
    id: "payment_received",
    label: "Payment Received",
    description: "When a payment is successfully processed",
  },
  {
    id: "payment_failed",
    label: "Payment Failed",
    description: "When a payment fails to process",
  },
  {
    id: "staff_alert",
    label: "Staff Alert",
    description: "Staff-related alerts (no-show, call-in sick, etc.)",
  },
  {
    id: "inventory_alert",
    label: "Inventory Alert",
    description: "Low stock or expiring inventory alerts",
  },
  {
    id: "customer_review",
    label: "Customer Review",
    description: "When a customer leaves a review",
  },
];

const CHANNELS: NotificationChannel[] = ["in_app", "email", "sms", "push"];

function useNotificationPreferences() {
  const qc = useQueryClient();
  const query = useQuery({
    queryKey: NOTIFICATION_PREFERENCES_KEY,
    queryFn: async () => {
      const res = await apiClient.get("/notifications/preferences");
      return res.data.preferences ?? [];
    },
    staleTime: 5 * 60 * 1000,
  });

  const mutation = useMutation({
    mutationFn: async (preferences: NotificationPreference[]) => {
      const res = await apiClient.post("/notifications/preferences", { preferences });
      return res.data.preferences ?? [];
    },
    onSuccess: (data) => {
      qc.setQueryData(NOTIFICATION_PREFERENCES_KEY, data);
    },
  });

  return { ...query, savePreferences: mutation.mutateAsync, isSaving: mutation.isPending };
}

function preferenceKey(type: string, channel: NotificationChannel): string {
  return `${type}:${channel}`;
}

export default function NotificationSettings() {
  const navigate = useNavigate();
  const { data: rawPrefs = [], isLoading, savePreferences, isSaving } = useNotificationPreferences();

  const [prefs, setPrefs] = useState<Map<string, boolean>>(new Map());
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    const map = new Map<string, boolean>();
    DEFAULT_NOTIFICATION_TYPES.forEach((t) =>
      CHANNELS.forEach((c) => {
        const found = rawPrefs.find((p: NotificationPreference) => p.notification_type === t.id && p.channel === c);
        map.set(preferenceKey(t.id, c), found?.enabled ?? true);
      })
    );
    setPrefs(map);
  }, [rawPrefs]);

  const handleToggle = useCallback((typeId: string, channel: NotificationChannel) => {
    setPrefs((prev) => {
      const next = new Map(prev);
      next.set(preferenceKey(typeId, channel), !prev.get(preferenceKey(typeId, channel)));
      return next;
    });
    setSaved(false);
  }, []);

  const handleSave = useCallback(async () => {
    const preferences: NotificationPreference[] = [];
    DEFAULT_NOTIFICATION_TYPES.forEach((t) =>
      CHANNELS.forEach((c) => {
        preferences.push({
          notification_type: t.id,
          channel: c,
          enabled: prefs.get(preferenceKey(t.id, c)) ?? true,
        });
      })
    );
    try {
      await savePreferences(preferences);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch {
      toaster.create({
        title: "Save failed",
        description: "Could not update notification preferences",
        type: "error",
      });
    }
  }, [prefs, savePreferences]);

  const handleResetToDefaults = useCallback(() => {
    if (window.confirm("Reset all notification preferences to defaults?")) {
      const map = new Map<string, boolean>();
      DEFAULT_NOTIFICATION_TYPES.forEach((t) =>
        CHANNELS.forEach((c) => map.set(preferenceKey(t.id, c), true))
      );
      setPrefs(map);
      setSaved(false);
    }
  }, []);

  if (isLoading) {
    return (
      <Container maxW="6xl" py="6">
        <Stack gap="4">
          <Skeleton h="10" />
          <Skeleton h="40" />
          <Skeleton h="60" />
        </Stack>
      </Container>
    );
  }

  return (
    <Container maxW="6xl" py="6">
      <Stack gap="6">
        <Flex gap="4" align="center">
          <Button variant="ghost" onClick={() => navigate("/settings")}>
            <LuArrowLeft /> Back
          </Button>
          <Box>
            <Heading size="xl">Notification Preferences</Heading>
            <Text color="fg.muted">Manage how and when you receive notifications about your business</Text>
          </Box>
        </Flex>

        {saved && (
          <Box p="4" bg="green.500/10" border="1px" borderColor="green.200" rounded="lg" display="flex" flexDirection="row" alignItems="start" gap="3">
            <LuCheck color="green.500" />
            <Text fontSize="sm">Preferences saved successfully!</Text>
          </Box>
        )}

        <Card.Root>
          <Card.Body>
            <Stack gap="4">
              <Heading size="md">Notification Settings</Heading>
              <Table.Root>
                <Table.Header>
                  <Table.Row>
                    <Table.ColumnHeader>Notification Type</Table.ColumnHeader>
                    {CHANNELS.map((c) => (
                      <Table.ColumnHeader key={c} textAlign="center">{c.charAt(0).toUpperCase() + c.slice(1)}</Table.ColumnHeader>
                    ))}
                  </Table.Row>
                </Table.Header>
                <Table.Body>
                  {DEFAULT_NOTIFICATION_TYPES.map((type) => (
                    <Table.Row key={type.id}>
                      <Table.Cell>
                        <Box>
                          <Text fontSize="sm" fontWeight="medium">{type.label}</Text>
                          <Text fontSize="xs" color="fg.muted">{type.description}</Text>
                        </Box>
                      </Table.Cell>
                      {CHANNELS.map((channel) => (
                        <Table.Cell key={channel} textAlign="center">
                          <Switch.Root
                            checked={prefs.get(preferenceKey(type.id, channel)) ?? true}
                            onCheckedChange={() => handleToggle(type.id, channel)}
                            disabled={isSaving}
                          >
                            <Switch.HiddenInput />
                            <Switch.Control>
                              <Switch.Thumb />
                            </Switch.Control>
                          </Switch.Root>
                        </Table.Cell>
                      ))}
                    </Table.Row>
                  ))}
                </Table.Body>
              </Table.Root>
            </Stack>
          </Card.Body>
        </Card.Root>

        <Flex justify="end" gap="3">
          <Button variant="outline" onClick={handleResetToDefaults} disabled={isSaving}>
            Reset to Defaults
          </Button>
          <Button onClick={handleSave} loading={isSaving}>
            <LuCheck /> Save Preferences
          </Button>
        </Flex>
      </Stack>
    </Container>
  );
}