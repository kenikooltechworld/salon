import { Box, Button, Card, Flex, Skeleton, Stack, Text } from "@chakra-ui/react"
import { ChartIcon, DownloadIcon } from "@/components/icons"
import { formatCurrency } from "@/lib/utils/format"
import type { RevenueAnalytics } from "@/features/auth/types"
import { useState } from "react"

interface RevenueChartProps {
  data?: RevenueAnalytics
  isLoading?: boolean
  error?: string
  onRetry?: () => void
  onPeriodChange?: (period: "daily" | "weekly" | "monthly") => void
  currency?: string
}

export function RevenueChart({
  data,
  isLoading = false,
  error,
  onRetry,
  onPeriodChange,
  currency = "NGN",
}: RevenueChartProps) {
  const [period, setPeriod] = useState<"daily" | "weekly" | "monthly">("daily")

  const handlePeriodChange = (newPeriod: "daily" | "weekly" | "monthly") => {
    setPeriod(newPeriod)
    onPeriodChange?.(newPeriod)
  }

  const handleExportCSV = () => {
    if (!data) return

    let chartData: { date: string; revenue: number; label?: string }[] = []
    if (period === "daily") {
      chartData = data.dailyRevenue
    } else if (period === "weekly") {
      chartData = data.weeklyRevenue
    } else {
      chartData = data.monthlyRevenue
    }

    const headers = ["Period", "Revenue"]
    const rows = chartData.map((item) => [item.label || item.date, item.revenue.toFixed(2)])

    const csvContent = [headers.join(","), ...rows.map((row) => row.join(","))].join("\n")

    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" })
    const link = document.createElement("a")
    const url = URL.createObjectURL(blob)
    link.setAttribute("href", url)
    link.setAttribute(
      "download",
      `revenue-${period}-${new Date().toISOString().split("T")[0]}.csv`,
    )
    link.style.visibility = "hidden"
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  }

  const handleExportPDF = async () => {
    if (!data) return

    const { jsPDF } = await import("jspdf")
    const doc = new jsPDF()
    const pageWidth = doc.internal.pageSize.getWidth()

    doc.setFontSize(18)
    doc.text("Revenue Analytics Report", pageWidth / 2, 20, { align: "center" })

    doc.setFontSize(12)
    doc.text(`Period: ${period.charAt(0).toUpperCase() + period.slice(1)}`, 20, 35)
    doc.text(`Generated: ${new Date().toLocaleDateString()}`, 20, 42)

    doc.setFontSize(14)
    doc.text("Summary", 20, 55)
    doc.setFontSize(11)
    doc.text(
      `Total Revenue: ${formatCurrency(data.totalRevenue, currency)}`,
      20,
      65,
    )
    doc.text(
      `Average Daily Revenue: ${formatCurrency(data.averageDailyRevenue, currency)}`,
      20,
      72,
    )
    doc.text(`Growth: ${data.growthPercentage.toFixed(1)}%`, 20, 79)

    doc.setFontSize(14)
    doc.text("Revenue by Service", 20, 95)
    doc.setFontSize(10)
    let yPos = 105
    data.byService.slice(0, 5).forEach((service) => {
      doc.text(
        `${service.serviceName}: ${formatCurrency(service.revenue, currency)} (${service.percentage.toFixed(1)}%)`,
        25,
        yPos,
      )
      yPos += 7
    })

    doc.setFontSize(14)
    doc.text("Top Staff by Revenue", 20, yPos + 10)
    doc.setFontSize(10)
    yPos += 20
    data.byStaff.slice(0, 5).forEach((staff) => {
      doc.text(
        `${staff.staffName}: ${formatCurrency(staff.revenue, currency)} (${staff.percentage.toFixed(1)}%)`,
        25,
        yPos,
      )
      yPos += 7
    })

    doc.save(`revenue-${period}-${new Date().toISOString().split("T")[0]}.pdf`)
  }

  if (isLoading) {
    return (
      <Card.Root>
        <Card.Header>
          <Card.Title className="flex items-center gap-2">
            <ChartIcon size={20} /> Revenue Analytics
          </Card.Title>
        </Card.Header>
        <Card.Body className="space-y-4">
          <Skeleton className="h-64 w-full" />
          <Skeleton className="h-10 w-full" />
        </Card.Body>
      </Card.Root>
    )
  }

  if (error) {
    return (
      <Card.Root className="border-red.200 bg-red.50">
        <Card.Header>
          <Card.Title className="flex items-center gap-2">
            <ChartIcon size={20} /> Revenue Analytics
          </Card.Title>
        </Card.Header>
        <Card.Body className="space-y-2">
          <p className="text-sm text-red.500 font-medium">Unable to load revenue data</p>
          <p className="text-sm text.fg.muted">{error}</p>
          {onRetry && (
            <Button variant="outline" size="sm" onClick={onRetry} className="w-full">
              Retry
            </Button>
          )}
        </Card.Body>
      </Card.Root>
    )
  }

  const chartData =
    period === "daily"
      ? data?.dailyRevenue
      : period === "weekly"
        ? data?.weeklyRevenue
        : data?.monthlyRevenue
  const maxRevenue = Math.max(0, ...(chartData ?? []).map((point) => point.revenue))

  if (!chartData || chartData.length === 0) {
    return (
      <Card.Root>
        <Card.Header>
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <Card.Title className="flex items-center gap-2">
              <ChartIcon size={20} /> Revenue Analytics
            </Card.Title>
            <div className="flex flex-wrap gap-2">
              <Button
                variant={period === "daily" ? "solid" : "outline"}
                size="sm"
                onClick={() => handlePeriodChange("daily")}
              >
                Daily
              </Button>
              <Button
                variant={period === "weekly" ? "solid" : "outline"}
                size="sm"
                onClick={() => handlePeriodChange("weekly")}
              >
                Weekly
              </Button>
              <Button
                variant={period === "monthly" ? "solid" : "outline"}
                size="sm"
                onClick={() => handlePeriodChange("monthly")}
              >
                Monthly
              </Button>
            </div>
          </div>
        </Card.Header>
        <Card.Body>
          <div className="text-center py-12 text.fg.muted">
            <ChartIcon size={48} className="mx-auto mb-4 opacity-50" />
            <p className="text-lg font-medium">No revenue data available yet</p>
            <p className="text-sm mt-2">
              Revenue data will appear here once you have completed appointments
            </p>
          </div>
        </Card.Body>
      </Card.Root>
    )
  }

  return (
    <Card.Root>
      <Card.Header>
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <Card.Title className="flex items-center gap-2">
            <ChartIcon size={20} /> Revenue Analytics
          </Card.Title>
          <div className="flex flex-wrap gap-2">
            <Button
              variant={period === "daily" ? "solid" : "outline"}
              size="sm"
              onClick={() => handlePeriodChange("daily")}
            >
              Daily
            </Button>
            <Button
              variant={period === "weekly" ? "solid" : "outline"}
              size="sm"
              onClick={() => handlePeriodChange("weekly")}
            >
              Weekly
            </Button>
            <Button
              variant={period === "monthly" ? "solid" : "outline"}
              size="sm"
              onClick={() => handlePeriodChange("monthly")}
            >
              Monthly
            </Button>
          </div>
        </div>
      </Card.Header>
      <Card.Body className="space-y-6">
        <Box overflowX="auto" aria-label={`${period} revenue chart`}>
          <Flex align="end" gap="3" minW="max-content" h="64" px="2" role="img" aria-label={`Revenue by ${period} period`}>
            {chartData.map((point) => {
              const height = maxRevenue > 0 ? Math.max((point.revenue / maxRevenue) * 78, 2) : 2
              const parsedDate = new Date(point.date)
              const label = point.label || (
                Number.isNaN(parsedDate.getTime())
                  ? point.date
                  : parsedDate.toLocaleDateString(undefined, { month: "short", day: "numeric" })
              )
              return (
                <Stack key={point.date} align="center" justify="end" gap="2" h="full" minW="12">
                  <Text fontSize="xs" color="fg.muted" title={formatCurrency(point.revenue, currency)}>
                    {formatCurrency(point.revenue, currency)}
                  </Text>
                  <Box
                    role="presentation"
                    w="8"
                    h={`${height}%`}
                    minH="1"
                    bg="blue.500"
                    roundedTop="sm"
                    title={`${label}: ${formatCurrency(point.revenue, currency)}`}
                  />
                  <Text fontSize="xs" color="fg.muted" whiteSpace="nowrap">{label}</Text>
                </Stack>
              )
            })}
          </Flex>
        </Box>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="space-y-1">
            <p className="text-xs" style={{ color: "var(--fg.muted)" }}>
              Total Revenue
            </p>
            <p
              className="text-2xl font-bold"
              style={{ color: "var(--fg)" }}
            >
              {formatCurrency(data?.totalRevenue ?? 0, currency)}
            </p>
          </div>
          <div className="space-y-1">
            <p className="text-xs" style={{ color: "var(--fg.muted)" }}>
              Average Daily
            </p>
            <p
              className="text-2xl font-bold"
              style={{ color: "var(--fg)" }}
            >
              {formatCurrency(data?.averageDailyRevenue ?? 0, currency)}
            </p>
          </div>
          <div className="space-y-1">
            <p className="text-xs" style={{ color: "var(--fg.muted)" }}>
              Growth
            </p>
            {data && (
              <p
                className="text-2xl font-bold"
                style={{
                  color: (data.growthPercentage ?? 0) >= 0 ? "green.500" : "red.500",
                }}
              >
                {(data.growthPercentage ?? 0) >= 0 ? "+" : ""}{(data.growthPercentage ?? 0).toFixed(1)}%
              </p>
            )}
          </div>
        </div>

        <div className="space-y-2">
          <h4
            className="font-medium text-sm"
            style={{ color: "var(--fg)" }}
          >
            Revenue by Service
          </h4>
          <div className="space-y-2">
            {data?.byService?.slice(0, 5).map((service) => (
              <div
                key={service.serviceName}
                className="flex items-center justify-between text-sm"
              >
                <span style={{ color: "var(--fg.muted)" }}>
                  {service.serviceName}
                </span>
                <div className="flex items-center gap-2">
                  <div
                    className="w-24 rounded-full h-2"
                    style={{ backgroundColor: "var(--muted)" }}
                  >
                    <div
                      className="h-2 rounded-full"
                      style={{
                        width: `${service.percentage}%`,
                        backgroundColor: "var(--primary)",
                      }}
                    />
                  </div>
                  <span
                    className="font-medium w-16 text-right"
                    style={{ color: "var(--fg)" }}
                  >
                    {formatCurrency(service.revenue, currency)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-2">
          <h4
            className="font-medium text-sm"
            style={{ color: "var(--fg)" }}
          >
            Top Staff by Revenue
          </h4>
          <div className="space-y-2">
            {data?.byStaff?.slice(0, 5).map((staff) => (
              <div
                key={staff.staffName}
                className="flex items-center justify-between text-sm"
              >
                <span style={{ color: "var(--fg.muted)" }}>
                  {staff.staffName}
                </span>
                <div className="flex items-center gap-2">
                  <div
                    className="w-24 rounded-full h-2"
                    style={{ backgroundColor: "var(--muted)" }}
                  >
                    <div
                      className="h-2 rounded-full"
                      style={{
                        width: `${staff.percentage}%`,
                        backgroundColor: "var(--primary)",
                      }}
                    />
                  </div>
                  <span
                    className="font-medium w-16 text-right"
                    style={{ color: "var(--fg)" }}
                  >
                    {formatCurrency(staff.revenue, currency)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="flex flex-col sm:flex-row gap-2">
          <Button variant="outline" size="sm" onClick={handleExportPDF}>
            <DownloadIcon size={14} className="mr-1" /> Export PDF
          </Button>
          <Button variant="outline" size="sm" onClick={handleExportCSV}>
            <DownloadIcon size={14} className="mr-1" /> Export CSV
          </Button>
        </div>
      </Card.Body>
    </Card.Root>
  )
}