import { Badge, Box, Button, Card, Container, Flex, Grid, Heading, HStack, Image, Input, SimpleGrid, Skeleton, Stack, Text, VStack } from "@chakra-ui/react";
import { motion } from "motion/react";
import { LuMail, LuMapPin, LuPhone, LuSparkles } from "react-icons/lu";
import { Link } from "react-router-dom";
import { usePublicServiceAddons, usePublicServicePackages, usePublicServices, usePublicTenant } from "@/hooks/usePublicTenant";
import { useCreatePublicBooking } from "@/hooks/usePublicBooking";
import {
  ServiceSelector,
  StaffSelector,
  TimeSlotSelector,
  formatDuration,
  formatPrice,
} from "@/components/public/BookingWizard";
import { useState } from "react";
import { COUNTRIES } from "@/lib/constants/countries";

type WizardStep = "landing" | "service" | "staff" | "slot" | "form" | "confirm";

export default function PublicBookingPage() {
  const tenantQ = usePublicTenant();
  const servicesQ = usePublicServices();
  const packagesQ = usePublicServicePackages();
  const addonsQ = usePublicServiceAddons();
  const tenant = tenantQ.data;
  const primaryColor = tenant?.primary_color || "#000000";
  const services = (servicesQ.data?.services || []).filter((s: any) => s.is_active && s.is_published);
  const packages = (packagesQ.data?.packages || []).filter((p: any) => p.is_active);
  const addons = (addonsQ.data?.addons || []).filter((a: any) => a.is_active);

  const createMutation = useCreatePublicBooking();

  const [step, setStep] = useState<WizardStep>("landing");
  const [selectedService, setSelectedService] = useState<any | null>(null);
  const [selectedStaff, setSelectedStaff] = useState<any | null>(null);
  const [bookingDate, setBookingDate] = useState("");
  const [bookingTime, setBookingTime] = useState("");
  const [formData, setFormData] = useState({
    customer_name: tenant?.name || "",
    customer_email: tenant?.email || "",
    customer_phone: "",
    notes: "",
    payment_option: "later",
  });
  const [creating, setCreating] = useState(false);
  const [booking, setBooking] = useState<any | null>(null);

  if (tenantQ.isLoading) {
    return <Container maxW="7xl" py="10"><Stack gap="4"><Skeleton h="16" /><Skeleton h="64" /><Skeleton h="40" /></Stack></Container>;
  }

  if (tenantQ.isError || !tenant) {
    return (
      <Box minH="100vh" bg="bg.canvas" display="grid" placeItems="center" p="6">
        <Card.Root maxW="lg" w="full"><Card.Body><Stack gap="3" textAlign="center">
          <Heading size="lg">Salon Not Found</Heading>
          <Text color="fg.muted">The salon you are looking for is unavailable or not published.</Text>
        </Stack></Card.Body></Card.Root>
      </Box>
    );
  }

  const handleServiceSelect = (service: any) => {
    setSelectedService(service);
    setSelectedStaff(null);
    setBookingDate("");
    setBookingTime("");
    setStep("service");
  };

  const handleStaffSelect = (staff: any) => {
    setSelectedStaff(staff);
    setBookingDate("");
    setBookingTime("");
    setStep("slot");
  };

  const handleDateChange = (date: string) => {
    setBookingDate(date);
  };

  const handleSlotSelect = (slot: any) => {
    setBookingTime(slot.time);
    setStep("form");
  };

  const handleFormSubmit = async () => {
    if (!selectedService || !selectedStaff) return;
    setCreating(true);
    try {
      const input = {
        service_id: selectedService.id,
        staff_id: selectedStaff.id,
        booking_date: bookingDate,
        booking_time: bookingTime,
        customer_name: formData.customer_name,
        customer_email: formData.customer_email,
        customer_phone: formData.customer_phone,
        notes: formData.notes,
        payment_option: formData.payment_option as "later" | "now" | undefined,
      };
      const result = await createMutation.mutateAsync(input);
      setBooking(result);
      setStep("confirm");
    } catch (e: any) {
      console.error("Booking failed", e);
    } finally {
      setCreating(false);
    }
  };

  const handleBack = () => {
    if (step === "form") setStep("slot");
    else if (step === "slot") setStep("staff");
    else if (step === "service") setStep("landing");
  };

  // ---- Render based on step ----
  if (step === "landing") {
    return (
      <Box bg="bg.canvas" minH="100vh">
        <Box borderBottomWidth="1px" bg="bg.panel" position="sticky" top="0" zIndex="10" backdropFilter="blur(8px)">
          <Container maxW="7xl" py="4">
            <Flex justify="space-between" align="center" gap="4">
              <HStack gap="3">
                {tenant.logo_url ? <Image src={tenant.logo_url} alt={tenant.name} boxSize="10" rounded="lg" objectFit="cover" /> : <Box boxSize="10" rounded="lg" bg={primaryColor} />}
                <Box>
                  <Heading size="md" lineClamp="1">{tenant.name}</Heading>
                  <Text fontSize="xs" color="fg.muted">{tenant.subdomain}.kenikoolsalon.com</Text>
                </Box>
              </HStack>
              <HStack>
                <Button asChild variant="outline"><Link to="/public/login">Sign in</Link></Button>
                <Button asChild bg={primaryColor} color="#fff"><a href="#services">Book now</a></Button>
              </HStack>
            </Flex>
          </Container>
        </Box>

        <Container maxW="7xl" py={{ base: "10", md: "16" }}>
          <Grid templateColumns={{ base: "1fr", lg: "1.1fr 0.9fr" }} gap="10" alignItems="center">
            <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}><Stack gap="6">
              <Badge w="fit" bg={primaryColor} color="#fff" variant="subtle"><HStack gap="1"><LuSparkles /><Text>Online booking</Text></HStack></Badge>
              <Heading size={{ base: "2xl", md: "4xl" }} lineHeight="1.1">{tenant.description || `Book your next appointment at ${tenant.name}`}</Heading>
              <Text color="fg.muted" fontSize="lg">Browse services, packages, and add-ons. Fast booking, clear pricing, and professional service.</Text>
              <HStack gap="3" flexWrap="wrap">
                <Button asChild size="lg" bg={primaryColor} color="#fff"><a href="#services">Explore services</a></Button>
                {tenant.phone && <Button asChild size="lg" variant="outline"><a href={`tel:${tenant.phone}`}><LuPhone /> Call</a></Button>}
              </HStack>
              <SimpleGrid columns={{ base: 1, sm: 3 }} gap="3">
                <Card.Root variant="subtle"><Card.Body><Text fontSize="xs" color="fg.muted">Services</Text><Heading size="lg">{services.length}</Heading></Card.Body></Card.Root>
                <Card.Root variant="subtle"><Card.Body><Text fontSize="xs" color="fg.muted">Packages</Text><Heading size="lg">{packages.length}</Heading></Card.Body></Card.Root>
                <Card.Root variant="subtle"><Card.Body><Text fontSize="xs" color="fg.muted">Add-ons</Text><Heading size="lg">{addons.length}</Heading></Card.Body></Card.Root>
              </SimpleGrid>
            </Stack></motion.div>
            <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}><Card.Root overflow="hidden">
              <Card.Body>
                <Stack gap="4">
                  <Heading size="md">Contact & location</Heading>
                  {tenant.email && <HStack><LuMail /><Text>{tenant.email}</Text></HStack>}
                  {tenant.phone && <HStack><LuPhone /><Text>{tenant.phone}</Text></HStack>}
                  <HStack align="start"><LuMapPin /><Text color="fg.muted">Book online and we’ll confirm your appointment details.</Text></HStack>
                  <Box borderTopWidth="1px" pt="4">
                    <Text fontSize="sm" color="fg.muted">Public booking is enabled for published services.</Text>
                  </Box>
                </Stack>
              </Card.Body>
            </Card.Root></motion.div>
          </Grid>

          <Box id="services" py="14">
            <Container maxW="7xl"><Stack gap="6">
              <Box><Heading size="xl">Services</Heading><Text color="fg.muted">Choose from available services.</Text></Box>
              <ServiceSelector onSelect={handleServiceSelect} />
            </Stack></Container>
          </Box>
        </Container>
      </Box>
    );
  }

  if (step === "service") {
    return (
      <Container maxW="7xl" py="8">
        <Box my="4">
          <Button variant="outline" mb="4" onClick={handleBack}>← Back to services</Button>
        </Box>
        <StaffSelector serviceId={selectedService.id} onSelect={handleStaffSelect} />
      </Container>
    );
  }

  if (step === "slot") {
    return (
      <Container maxW="7xl" py="8">
        <Box my="4">
          <Button variant="outline" mb="4" onClick={handleBack}>← Back to staff</Button>
        </Box>
        <Input
          type="date"
          mb="4"
          onChange={(e) => handleDateChange(e.target.value)}
        />
        <TimeSlotSelector
          serviceId={selectedService.id}
          staffId={selectedStaff.id}
          date={bookingDate}
          onSelect={handleSlotSelect}
        />
      </Container>
    );
  }

  if (step === "form") {
    return (
      <Container maxW="7xl" py="8">
        <Box my="4">
          <Button variant="outline" mb="4" onClick={handleBack}>← Back to time slots</Button>
        </Box>
        <Stack gap="3">
          <Input
            name="customer_name"
            placeholder="Customer name"
            value={formData.customer_name}
            onChange={(e) => setFormData(prev => ({ ...prev, customer_name: e.target.value }))}
            required
          />
          <Input
            name="customer_email"
            type="email"
            placeholder="john@example.com"
            value={formData.customer_email}
            onChange={(e) => setFormData(prev => ({ ...prev, customer_email: e.target.value }))}
            required
          />
          <Input
            name="customer_phone"
            placeholder={`${COUNTRIES[0].dial_code} 123 456 7890`}
            value={formData.customer_phone}
            onChange={(e) => setFormData(prev => ({ ...prev, customer_phone: e.target.value }))}
            required
          />
          <Input
            name="notes"
            placeholder="Any special requests..."
            value={formData.notes}
            onChange={(e) => setFormData(prev => ({ ...prev, notes: e.target.value }))}
          />
        </Stack>
        <Button
          bg="green"
          color="white"
          w="100%"
          onClick={handleFormSubmit}
          disabled={creating}
        >
          {creating ? "Booking…" : "Confirm Booking"}
        </Button>
      </Container>
    );
  }

  if (step === "confirm") {
    return (
      <Container maxW="7xl" py="8">
        <Box py="6">
          <Card.Root py="6">
            <Card.Header><Text fontWeight="semibold" textAlign="center">Booking Confirmation</Text></Card.Header>
            <Card.Body textAlign="center" py="4">
              <VStack gap="3" align="center">
                <Text fontSize="xl" color="green">✓ Appointment Booked</Text>
                <Stack gap="2">
                  <Text fontSize="sm" color="fg.muted">{booking?.customer_name}</Text>
                  <Text fontSize="sm" color="fg.muted">
                    {booking?.booking_date} at {booking?.booking_time}
                  </Text>
                  <Text fontSize="sm" color="fg.muted">
                    Service: {booking?.service_name || "—"}
                  </Text>
                  <Text fontSize="sm" color="fg.muted">
                    Staff: {booking?.staff_name || "—"}
                  </Text>
                </Stack>
                <Stack gap="2">
                  <Text fontSize="sm" color="fg.muted">Duration: {formatDuration(booking?.duration_minutes || 0)}</Text>
                  <Text fontSize="sm" color="fg.muted">
                    Total: {formatPrice(booking?.total_price || 0)}
                  </Text>
                </Stack>
              </VStack>
            </Card.Body>
            <Card.Footer textAlign="center">
              <Button bg="green" color="white" w="100%">View appointment</Button>
            </Card.Footer>
          </Card.Root>
        </Box>
      </Container>
    );
  }

  // fallback
  return <Text>Unknown step</Text>;
}
