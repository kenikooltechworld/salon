import { Box, Heading, Text } from "@chakra-ui/react"

interface DashboardHeaderProps {
  onSettingsClick?: () => void
}

export function DashboardHeader({ onSettingsClick: _onSettingsClick }: DashboardHeaderProps) {
  return (
    <Box>
      <Heading size="xl" fontWeight="bold">
        Dashboard
      </Heading>
      <Text color="fg.muted" mt="1">
        Welcome back! Here's your business overview.
      </Text>
    </Box>
  )
}