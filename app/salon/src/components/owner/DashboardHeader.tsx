import { Box, Button, Flex, Heading, Text } from "@chakra-ui/react"
import { LuSettings } from "react-icons/lu"

interface DashboardHeaderProps {
  onSettingsClick?: () => void
}

export function DashboardHeader({ onSettingsClick }: DashboardHeaderProps) {
  return (
    <Flex align="center" justify="space-between" w="full">
      <Box>
        <Heading size="xl" fontWeight="bold">Dashboard</Heading>
        <Text color="fg.muted" mt="1">Welcome back! Here's your business overview.</Text>
      </Box>
      <Button variant="outline" aria-label="Settings" title="Settings" onClick={onSettingsClick}>
        <LuSettings size={20} />
      </Button>
    </Flex>
  )
}