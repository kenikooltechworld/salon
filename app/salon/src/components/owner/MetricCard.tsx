import { Box, Button, Card, Flex, Skeleton, Stack, Text } from "@chakra-ui/react"
import { LuRefreshCw, LuTrendingDown, LuTrendingUp } from "react-icons/lu"
import type { ReactNode } from "react"

interface MetricCardProps {
  title: string
  value: string | number
  unit?: string
  trend?: "up" | "down" | "neutral"
  trendPercentage?: number
  comparison?: string
  icon?: ReactNode
  onClick?: () => void
  isLoading?: boolean
  error?: string
  onRetry?: () => void
}

export function MetricCard({
  title,
  value,
  unit = "",
  trend,
  trendPercentage,
  comparison,
  icon,
  onClick,
  isLoading = false,
  error,
  onRetry,
}: MetricCardProps) {
  if (isLoading) {
    return (
      <Card.Root>
        <Card.Header pb="3">
          <Text fontSize="sm" fontWeight="medium" color="fg.muted">{title}</Text>
        </Card.Header>
        <Card.Body gap="3">
          <Skeleton h="8" w="24" />
          <Skeleton h="4" w="32" />
        </Card.Body>
      </Card.Root>
    )
  }

  if (error) {
    return (
      <Card.Root borderColor="red.200" bg="red.50">
        <Card.Header pb="3">
          <Text fontSize="sm" fontWeight="medium" color="fg.muted">{title}</Text>
        </Card.Header>
        <Card.Body gap="2">
          <Text fontSize="xs" fontWeight="medium" color="red.500">Unable to load metric</Text>
          <Text fontSize="xs" color="fg.muted">{error || "Network error. Please try again."}</Text>
          {onRetry && (
            <Button variant="outline" size="xs" onClick={(e) => { e.stopPropagation(); onRetry() }} w="full">
              <LuRefreshCw size={14} /> Retry
            </Button>
          )}
        </Card.Body>
      </Card.Root>
    )
  }

  const trendColor = trend === "up" ? "green.500" : trend === "down" ? "red.500" : "fg.muted"

  return (
    <Card.Root
      _hover={{ boxShadow: "md", transition: "box-shadow 0.2s" }}
      cursor={onClick ? "pointer" : "default"}
      onClick={onClick}
    >
      <Card.Header pb="3">
        <Flex align="center" justify="space-between">
          <Text fontSize="sm" fontWeight="medium" color="fg.muted">{title}</Text>
          {icon && <Box color="primary">{icon}</Box>}
        </Flex>
      </Card.Header>
      <Card.Body gap="3">
        <Flex align="baseline" gap="1">
          <Text fontSize="3xl" fontWeight="bold">{value}</Text>
          {unit && <Text fontSize="sm" color="fg.muted">{unit}</Text>}
        </Flex>
        {(trend || comparison) && (
          <Stack gap="1">
            {trend && trendPercentage !== undefined && (
              <Flex align="center" gap="1" fontSize="sm" fontWeight="medium" color={trendColor}>
                {trend === "up" ? <LuTrendingUp size={16} /> : trend === "down" ? <LuTrendingDown size={16} /> : null}
                <Text>{Math.abs(trendPercentage)}%</Text>
              </Flex>
            )}
            {comparison && <Text fontSize="xs" color="fg.muted">{comparison}</Text>}
          </Stack>
        )}
        {onRetry && (
          <Button variant="ghost" size="xs" onClick={(e) => { e.stopPropagation(); onRetry() }} title="Refresh this metric" px="2">
            <LuRefreshCw size={14} />
          </Button>
        )}
      </Card.Body>
    </Card.Root>
  )
}