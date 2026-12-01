import { Box, Button, Card, Container, Flex, Heading, Stack, Text } from "@chakra-ui/react";
import { useNavigate } from "react-router-dom";
import { useState } from "react";
import { LuArrowLeft, LuCheck } from "react-icons/lu";
import { toaster } from "@/components/ui/toaster";

export default function LocationsSettings() {
  const navigate = useNavigate();
  const [saved, setSaved] = useState(false);

  const handleSave = () => {
    toaster.create({
      title: "Locations saved",
      description: "Location preferences updated successfully",
      type: "success",
    });
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <Container maxW="6xl" py="6">
      <Stack gap="6">
        <Flex gap="4" align="center">
          <Button variant="ghost" onClick={() => navigate("/settings")}>
            <LuArrowLeft /> Back
          </Button>
          <Box>
            <Heading size="xl">Locations</Heading>
            <Text color="fg.muted">Manage salon locations for bookings and resources</Text>
          </Box>
        </Flex>

        {saved && (
          <Box p="4" bg="green.500/10" border="1px" borderColor="green.200" rounded="lg" display="flex" flexDirection="row" alignItems="start" gap="3">
            <LuCheck color="green.500" />
            <Text fontSize="sm">Locations saved successfully!</Text>
          </Box>
        )}

        <Card.Root>
          <Card.Body>
            <Stack gap="4">
              <Heading size="md">Location Management</Heading>
              <Text fontSize="sm" color="fg.muted">
                Configure salon locations where services and appointments can be booked.
                Each location can have its own address, phone, and operating hours.
              </Text>
            </Stack>
          </Card.Body>
        </Card.Root>

        <Flex justify="end">
          <Button onClick={handleSave}>
            <LuCheck /> Save Changes
          </Button>
        </Flex>
      </Stack>
    </Container>
  );
}