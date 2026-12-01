import { useCallback, useEffect, useState } from "react";
import { Box, Button, Card, Container, Flex, Heading, Skeleton, Stack, Switch, Table, Text } from "@chakra-ui/react";
import { useNavigate } from "react-router-dom";
import { LuArrowLeft, LuCheck } from "react-icons/lu";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { toaster } from "@/components/ui/toaster";
import { type NotificationChannel, type NotificationPreference } from "@/features/notifications";

export const SETTINGS_EMAIL_KEY = ["settings-email"] as const;

const DEFAULT_EMAIL_SETTINGS: { key: string; label: string; description: string }[] = [
  {
    key: "welcome_email",
    label: "Welcome Email",
    description: "Send welcome email to new customers",
  },
  {
    key: "appointment_reminder",
    label: "Appointment Reminder",
    description: "Send appointment reminder to customers",
  },
  {
    key: "payment_receipt",
    label: "Payment Receipt",
    description: "Send payment receipt after transactions",
  },
  {
    key: "review_request",
    label: "Review Request",
    description: "Request customer reviews after appointments",
  },
];

const CHANNELS: NotificationChannel[] = ["in_app", "email", "sms", "push"];

function useEmailSettings() {
  const qc = useQueryClient();
  const query = useQuery({
    queryKey: SETTINGS_EMAIL_KEY,
    queryFn: async () => {
      const res = await apiClient.get("/settings/email-templates");
      return res.data.preferences ?? [];
    },
    staleTime: 5 * 60 * 1000,
  });

  const mutation = useMutation({
    mutationFn: async (preferences: NotificationPreference[]) => {
      const res = await apiClient.post("/settings/email-templates", { preferences });
      return res.data.preferences ?? [];
    },
    onSuccess: (data) => {
      qc.setQueryData(SETTINGS_EMAIL_KEY, data);
    },
  });

  return { ...query, savePreferences: mutation.mutateAsync, isSaving: mutation.isPending };
}

function emailKey(key: string): string {
  return `email:${key}`;
}

export default function EmailTemplatesSettings() {
  const navigate = useNavigate();
  const { data: rawPrefs = [], isLoading, savePreferences, isSaving } = useEmailSettings();

  const [prefs, setPrefs] = useState<Map<string, boolean>>(new Map());
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    const map = new Map<string, boolean>();
    DEFAULT_EMAIL_SETTINGS.forEach((t) =>
      CHANNELS.forEach((c) => {
        const found = rawPrefs.find((p: NotificationPreference) => p.notification_type === t.key && p.channel === c);
        map.set(emailKey(t.key), found?.enabled ?? true);
      })
    );
    setPrefs(map);
  }, [rawPrefs]);

  const handleToggle = useCallback((key: string, _channel: NotificationChannel) => {
    setPrefs((prev) => {
      const next = new Map(prev);
      next.set(emailKey(key), !prev.get(emailKey(key)));
      return next;
    });
    setSaved(false);
  }, []);

  const handleSave = useCallback(async () => {
    const preferences: NotificationPreference[] = [];
    DEFAULT_EMAIL_SETTINGS.forEach((t) =>
      CHANNELS.forEach((c) => {
        preferences.push({
          notification_type: t.key,
          channel: c,
          enabled: prefs.get(emailKey(t.key)) ?? true,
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
        description: "Could not update email templates",
        type: "error",
      });
    }
  }, [prefs, savePreferences]);

  const handleResetToDefaults = useCallback(() => {
    if (window.confirm("Reset all email template preferences to defaults?")) {
      const map = new Map<string, boolean>();
      DEFAULT_EMAIL_SETTINGS.forEach((t) =>
        CHANNELS.forEach((_c) => map.set(emailKey(t.key), true))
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
            <Heading size="xl">Email Templates</Heading>
            <Text color="fg.muted">Customize customer welcome and notification emails</Text>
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
              <Heading size="md">Email Template Settings</Heading>
              <Table.Root>
                <Table.Header>
                  <Table.Row>
                    <Table.ColumnHeader>Email Template</Table.ColumnHeader>
                    {CHANNELS.map((c) => (
                      <Table.ColumnHeader key={c} textAlign="center">{c.charAt(0).toUpperCase() + c.slice(1)}</Table.ColumnHeader>
                    ))}
                  </Table.Row>
                </Table.Header>
                <Table.Body>
                  {DEFAULT_EMAIL_SETTINGS.map((type) => (
                    <Table.Row key={type.key}>
                      <Table.Cell>
                        <Box>
                          <Text fontSize="sm" fontWeight="medium">{type.label}</Text>
                          <Text fontSize="xs" color="fg.muted">{type.description}</Text>
                        </Box>
                      </Table.Cell>
                      {CHANNELS.map((channel) => (
                        <Table.Cell key={channel} textAlign="center">
                          <Switch.Root
                            checked={prefs.get(emailKey(type.key)) ?? true}
                            onCheckedChange={() => handleToggle(type.key, channel)}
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