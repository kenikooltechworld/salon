import {
  Badge,
  Box,
  Button,
  Card,
  HStack,
  Input,
  Spinner,
  Stack,
  Text,
  VStack,
} from "@chakra-ui/react";
import {
  usePublicStaff,
  usePublicAvailability,
  useCreatePublicBooking,
  type PublicStaff,
  type TimeSlot,
} from "@/hooks/usePublicBooking";
import { usePublicServices } from "@/hooks/usePublicTenant";
import { useState } from "react";

export function formatPrice(v: unknown) {
  const n = Number(v || 0);
  return `₦${n.toLocaleString()}`;
}

export function formatDuration(minutes: number) {
  if (minutes <= 0) return "—";
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (h > 0 && m > 0) return `${h}h ${m}m`;
  if (h > 0) return `${h}h`;
  return `${m} min`;
}

export function ServiceSelector({ onSelect }: { onSelect: (service: any) => void }) {
  const { data: services, isLoading } = usePublicServices();

  if (isLoading) return <Spinner size="xl" />;

  if (!services || services.length === 0) {
    return <Text color="fg.muted">No published services</Text>;
  }

  return (
    <Card.Root py="4">
      <Card.Header><Text fontWeight="semibold">Choose a service</Text></Card.Header>
      <Card.Body>
        <Stack gap="2">
          {services.map((s: any) => (
              <Button
              key={s.id}
              width="100%"
              borderColor={s.allow_public_booking ? "green" : "gray"}
              border="1px solid"
              onClick={() => onSelect(s)}
              disabled={!s.allow_public_booking}
            >
              <VStack gap="1">
                <Text fontWeight="medium">{s.name}</Text>
                <Text fontSize="sm" color="fg.muted">
                  {s.public_description || s.description || "Professional salon service"}
                </Text>
                <Text fontSize="sm" color="fg.muted">
                  {formatDuration(s.duration_minutes)} · {formatPrice(s.price)}
                </Text>
              </VStack>
            </Button>
          ))}
        </Stack>
      </Card.Body>
    </Card.Root>
  );
}

export function StaffSelector({ serviceId, onSelect }: { serviceId: string; onSelect: (staff: PublicStaff) => void }) {
  const { data: staff, isLoading, isError } = usePublicStaff(serviceId);

  if (isLoading) return <Spinner size="xl" />;

  if (isError || !staff || staff.length === 0) {
    return <Text color="fg.muted">No staff available</Text>;
  }

  return (
    <Card.Root py="4">
      <Card.Header><Text fontWeight="semibold">Choose a staff member</Text></Card.Header>
      <Card.Body>
        <Stack gap="2">
          {staff.map((st: PublicStaff) => (
              <Button
              key={st.id}
              width="100%"
              borderColor={st.is_available_for_public_booking ? "green" : "gray"}
              border="1px solid"
              onClick={() => onSelect(st)}
              disabled={!st.is_available_for_public_booking}
            >
              <HStack justify="between">
                <Text fontWeight="medium">
                  {st.first_name || st.last_name || "Staff"}
                </Text>
                {st.is_available_for_public_booking && <Badge colorPalette="green">Available</Badge>}
              </HStack>
            </Button>
          ))}
        </Stack>
      </Card.Body>
    </Card.Root>
  );
}

export function TimeSlotSelector({
  serviceId,
  staffId,
  date,
  onSelect,
}: {
  serviceId: string;
  staffId: string;
  date: string;
  onSelect: (slot: TimeSlot) => void;
}) {
  const { data: availability, isLoading } = usePublicAvailability(serviceId, staffId, date);

  if (isLoading) return <Spinner size="xl" />;

  if (!availability?.slots || availability?.slots.length === 0) {
    return <Text color="fg.muted">No slots available</Text>;
  }

  const slots = availability.slots.filter((s: TimeSlot) => s.available);

  return (
    <Card.Root py="4">
      <Card.Header><Text fontWeight="semibold">Choose a time slot</Text></Card.Header>
      <Card.Body>
        <Stack gap="2">
          {slots.map((s: TimeSlot) => (
            <Button
              key={s.time}
              width="100%"
              onClick={() => onSelect(s)}
              bg={s.available ? "green" : "gray"}
            >
              {s.time}
            </Button>
          ))}
          {slots.length === 0 && <Text color="fg.muted">No available slots</Text>}
        </Stack>
      </Card.Body>
    </Card.Root>
  );
}

export function BookingForm({ onSubmit }: { onSubmit: (data: any) => void }) {
  const [form, setForm] = useState({
    customer_name: "",
    customer_email: "",
    customer_phone: "",
    notes: "",
  });

  const handleChange = (e: any) => {
    const { name, value } = e.target;
    setForm({ ...form, [name]: value });
  };

  const handleSubmit = () => {
    onSubmit(form);
  };

  return (
    <Card.Root py="4">
      <Card.Header><Text fontWeight="semibold">Customer details</Text></Card.Header>
      <Card.Body>
        <Stack gap="3">
          <VStack gap="2" align="start">
            <Input
              name="customer_name"
              value={form.customer_name}
              onChange={handleChange}
              placeholder="John Doe"
              required
            />
            <Input
              name="customer_email"
              type="email"
              value={form.customer_email}
              onChange={handleChange}
              placeholder="john@example.com"
              required
            />
            <Input
              name="customer_phone"
              value={form.customer_phone}
              onChange={handleChange}
              placeholder="+2348012345678"
              required
            />
            <Input
              name="notes"
              value={form.notes}
              onChange={handleChange}
              placeholder="Any special requests..."
            />
          </VStack>
        </Stack>
      </Card.Body>
      <Card.Footer>
        <Button bg="green" color="white" w="100%" onClick={handleSubmit}>
          Confirm Booking
        </Button>
      </Card.Footer>
    </Card.Root>
  );
}

export function BookingConfirmation({ booking }: { booking: any }) {
  if (!booking) {
    return <Text>No booking found</Text>;
  }

  const duration = formatDuration(booking.duration_minutes || 0);

  return (
    <Card.Root py="6">
      <Card.Header><Text fontWeight="semibold" textAlign="center">Booking Confirmation</Text></Card.Header>
      <Card.Body textAlign="center" py="4">
        <VStack gap="3" align="center">
          <Text fontSize="xl" color="green">
            ✓ Appointment Booked
          </Text>
          <Stack gap="2">
            <Text fontSize="sm" color="fg.muted">
              {booking.customer_name}
            </Text>
            <Text fontSize="sm" color="fg.muted">
              {booking.booking_date} at {booking.booking_time}
            </Text>
            <Text fontSize="sm" color="fg.muted">
              Service: {booking.service_name || "—"}
            </Text>
            <Text fontSize="sm" color="fg.muted">
              Staff: {booking.staff_name || "—"}
            </Text>
          </Stack>
          <Stack gap="2">
            <Text fontSize="sm" color="fg.muted">
              Duration: {duration}
            </Text>
            <Text fontSize="sm" color="fg.muted">
              Total: {formatPrice(booking.total_price || 0)}
            </Text>
          </Stack>
        </VStack>
      </Card.Body>
      <Card.Footer textAlign="center">
        <Button bg="green" color="white" w="100%">View appointment</Button>
      </Card.Footer>
    </Card.Root>
  );
}

export function PublicBookingWizard() {
  const [step, setStep] = useState<string>("service");
  const [selectedService, setSelectedService] = useState<any | null>(null);
  const [selectedStaff, setSelectedStaff] = useState<PublicStaff | null>(null);
  const [bookingDate, setBookingDate] = useState("");
  const [bookingTime, setBookingTime] = useState("");
  const [formData, setFormData] = useState({
    customer_name: "",
    customer_email: "",
    customer_phone: "",
    notes: "",
  });
  const [booking, setBooking] = useState<any | null>(null);

  const createMutation = useCreatePublicBooking();


  const handleServiceSelect = (service: any) => {
    setSelectedService(service);
    setSelectedStaff(null);
    setBookingDate("");
    setBookingTime("");
    setStep("staff");
  };

  const handleStaffSelect = (staff: any) => {
    setSelectedStaff(staff);
    setBookingDate("");
    setBookingTime("");
    setStep("slot");
  };

  const handleDateChange = (e: any) => {
    const date = e.target.value;
    setBookingDate(date);
  };

  const handleSlotSelect = (slot: TimeSlot) => {
    setBookingTime(slot.time);
    setStep("form");
  };

  const handleFormSubmit = async () => {
    if (!selectedService || !selectedStaff) return;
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
        payment_option: "later" as const,
      };
      const result = await createMutation.mutateAsync(input);
      setBooking(result);
      setStep("confirm");
    } catch (e: any) {
      console.error("Booking failed", e);
    }
  };

  if (step === "service") {
    return (
      <Box py="20">
        <ServiceSelector onSelect={handleServiceSelect} />
      </Box>
    );
  }

  if (step === "staff") {
    if (!selectedService) return <Text>Select service first</Text>;
    return (
      <Box py="20">
        <StaffSelector serviceId={selectedService.id} onSelect={handleStaffSelect} />
      </Box>
    );
  }

  if (step === "slot") {
    if (!selectedStaff || !bookingDate) {
      return (
        <Box py="20">
          <Text>Select date first</Text>
          <Input type="date" onChange={handleDateChange} />
        </Box>
      );
    }
    return (
      <Box py="20">
        <Input type="date" value={bookingDate} onChange={(e) => handleDateChange(e.target.value)} />
        <TimeSlotSelector
          serviceId={selectedService.id}
          staffId={selectedStaff.id}
          date={bookingDate}
          onSelect={handleSlotSelect}
        />
      </Box>
    );
  }

  if (step === "form") {
    return (
      <Box py="20">
        <BookingForm
          onSubmit={(data: any) => {
            setFormData(data);
            handleFormSubmit();
          }}
        />
      </Box>
    );
  }

  if (step === "confirm") {
    return <BookingConfirmation booking={booking} />;
  }

  return <Text>Unknown step</Text>;
}
