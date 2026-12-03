import { useState } from "react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Alert, Box, Button, Card, Flex, Heading, Input, Stack, Text } from "@chakra-ui/react"
import { apiClient } from "@/lib/api"

interface InventoryItem {
  id: string
  name: string
  sku: string
  quantity: number
  reorder_level: number
  unit: string
  category: string | null
  expiry_date: string | null
}

interface InventoryForm {
  name: string
  sku: string
  quantity: string
  reorder_level: string
  unit: string
  category: string
  expiry_date: string
}

const initialForm: InventoryForm = {
  name: "",
  sku: "",
  quantity: "0",
  reorder_level: "10",
  unit: "unit",
  category: "",
  expiry_date: "",
}

export default function InventoryPage() {
  const queryClient = useQueryClient()
  const [form, setForm] = useState(initialForm)
  const [quantityDrafts, setQuantityDrafts] = useState<Record<string, string>>({})
  const inventory = useQuery({
    queryKey: ["inventory"],
    queryFn: async () => (await apiClient.get<{ data: InventoryItem[] }>("/inventory")).data.data,
  })
  const createItem = useMutation({
    mutationFn: async () => {
      await apiClient.post("/inventory", {
        ...form,
        quantity: Number(form.quantity),
        reorder_level: Number(form.reorder_level),
        category: form.category || null,
        expiry_date: form.expiry_date ? `${form.expiry_date}T00:00:00.000Z` : null,
      })
    },
    onSuccess: async () => {
      setForm(initialForm)
      await queryClient.invalidateQueries({ queryKey: ["inventory"] })
      await queryClient.invalidateQueries({ queryKey: ["owner", "metrics"] })
    },
  })
  const archiveItem = useMutation({
    mutationFn: async (id: string) => apiClient.delete(`/inventory/${id}`),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["inventory"] })
      await queryClient.invalidateQueries({ queryKey: ["owner", "metrics"] })
    },
  })
  const updateStock = useMutation({
    mutationFn: async ({ id, quantity }: { id: string; quantity: number }) => {
      await apiClient.patch(`/inventory/${id}`, { quantity })
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["inventory"] })
      await queryClient.invalidateQueries({ queryKey: ["owner", "metrics"] })
    },
  })

  const updateField = (field: keyof InventoryForm, value: string) => {
    setForm((current) => ({ ...current, [field]: value }))
  }

  return (
    <Stack maxW="6xl" mx="auto" gap={6}>
      <Box>
        <Heading size="xl">Inventory</Heading>
        <Text color="fg.muted">Track stock levels, reorder thresholds, and expiring items.</Text>
      </Box>

      {(inventory.error || createItem.error || archiveItem.error || updateStock.error) && (
        <Alert.Root status="error">
          <Alert.Indicator />
          <Alert.Description>
            {inventory.error?.message || createItem.error?.message || archiveItem.error?.message || updateStock.error?.message}
          </Alert.Description>
        </Alert.Root>
      )}

      <Card.Root>
        <Card.Header><Card.Title>Add inventory item</Card.Title></Card.Header>
        <Card.Body>
          <Stack gap={3}>
            <Flex gap={3} wrap="wrap">
              <Input aria-label="Item name" placeholder="Item name" value={form.name} onChange={(event) => updateField("name", event.target.value)} required flex="1" minW="180px" />
              <Input aria-label="SKU" placeholder="SKU" value={form.sku} onChange={(event) => updateField("sku", event.target.value)} required flex="1" minW="140px" />
              <Input aria-label="Category" placeholder="Category" value={form.category} onChange={(event) => updateField("category", event.target.value)} flex="1" minW="140px" />
              <Input aria-label="Expiry date" type="date" value={form.expiry_date} onChange={(event) => updateField("expiry_date", event.target.value)} w="170px" />
            </Flex>
            <Flex gap={3} wrap="wrap">
              <Input aria-label="Quantity" type="number" min="0" placeholder="Quantity" value={form.quantity} onChange={(event) => updateField("quantity", event.target.value)} w="140px" />
              <Input aria-label="Reorder level" type="number" min="0" placeholder="Reorder level" value={form.reorder_level} onChange={(event) => updateField("reorder_level", event.target.value)} w="160px" />
              <Input aria-label="Unit" placeholder="Unit" value={form.unit} onChange={(event) => updateField("unit", event.target.value)} w="140px" />
              <Button onClick={() => createItem.mutate()} loading={createItem.isPending} disabled={!form.name.trim() || !form.sku.trim()}>
                Add item
              </Button>
            </Flex>
          </Stack>
        </Card.Body>
      </Card.Root>

      <Card.Root>
        <Card.Header><Card.Title>Stock</Card.Title></Card.Header>
        <Card.Body>
          {inventory.isLoading ? (
            <Text color="fg.muted">Loading inventory…</Text>
          ) : inventory.data?.length ? (
            <Stack gap={2}>
              {inventory.data.map((item) => (
                <Flex key={item.id} align="center" justify="space-between" gap={4} p={3} borderWidth="1px" rounded="md" wrap="wrap">
                  <Box flex="1" minW="180px">
                    <Text fontWeight="semibold">{item.name}</Text>
                    <Text fontSize="sm" color="fg.muted">{item.sku}{item.category ? ` · ${item.category}` : ""}</Text>
                  </Box>
                  <Text color={item.quantity < item.reorder_level ? "red.500" : "fg"}>{item.quantity} {item.unit}</Text>
                  <Text fontSize="sm" color="fg.muted">Reorder at {item.reorder_level}</Text>
                  {item.expiry_date && <Text fontSize="sm">Expires {new Date(item.expiry_date).toLocaleDateString()}</Text>}
                  <Flex gap={2} align="center">
                    <Input
                      aria-label={`Quantity for ${item.name}`}
                      type="number"
                      min="0"
                      w="100px"
                      value={quantityDrafts[item.id] ?? String(item.quantity)}
                      onChange={(event) => setQuantityDrafts((current) => ({ ...current, [item.id]: event.target.value }))}
                    />
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={Number(quantityDrafts[item.id] ?? item.quantity) === item.quantity}
                      loading={updateStock.isPending}
                      onClick={() => updateStock.mutate({ id: item.id, quantity: Number(quantityDrafts[item.id] ?? item.quantity) })}
                    >
                      Update stock
                    </Button>
                  </Flex>
                  <Button size="sm" variant="outline" onClick={() => archiveItem.mutate(item.id)} loading={archiveItem.isPending}>
                    Archive
                  </Button>
                </Flex>
              ))}
            </Stack>
          ) : (
            <Text color="fg.muted">No inventory items yet.</Text>
          )}
        </Card.Body>
      </Card.Root>
    </Stack>
  )
}
