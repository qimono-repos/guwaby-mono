/**
 * GUWABY Quantum API client — GraphQL over HTTP.
 *
 * Connects to the quantum-api backend for pet data, movement predictions,
 * and route optimization. Falls back to mock data when the API is unreachable.
 */

const API_URL = 'http://192.168.1.100:8008/graphql'; // dev machine LAN IP
const FALLBACK_URL = 'http://127.0.0.1:8008/graphql';

interface GraphQLResponse<T> {
  data?: T;
  errors?: Array<{message: string}>;
}

// ---------------------------------------------------------------------------
// Types matching the GraphQL schema
// ---------------------------------------------------------------------------

export interface Pet {
  id: string;
  name: string;
  species: string;
  breed: string;
  owner: string;
}

export interface LocationRecord {
  pet_id: string;
  lat: number;
  lng: number;
  timestamp: string;
  zone: string;
}

export interface PredictedLocation {
  pet_id: string;
  predicted_lat: number;
  predicted_lng: number;
  confidence: number;
  zone_prediction: string;
}

export interface Waypoint {
  lat: number;
  lng: number;
  pet_id: string;
  label: string;
  priority: number;
}

export interface OptimizedRoute {
  ordered_waypoints: Waypoint[];
  total_distance_km: number;
  quantum_backend: string;
  optimization_time_ms: number;
}

// ---------------------------------------------------------------------------
// Mock fallback data (used when API is unreachable)
// ---------------------------------------------------------------------------

const MOCK_PETS: Pet[] = [
  {id: 'luna', name: 'Luna', species: 'cat', breed: 'Siamese', owner: 'Alice'},
  {id: 'max', name: 'Max', species: 'dog', breed: 'Golden Retriever', owner: 'Bob'},
  {id: 'milo', name: 'Milo', species: 'cat', breed: 'Maine Coon', owner: 'Carol'},
  {id: 'bella', name: 'Bella', species: 'dog', breed: 'French Bulldog', owner: 'Dave'},
  {id: 'oliver', name: 'Oliver', species: 'cat', breed: 'British Shorthair', owner: 'Eve'},
  {id: 'charlie', name: 'Charlie', species: 'dog', breed: 'Labrador', owner: 'Frank'},
  {id: 'cleo', name: 'Cleo', species: 'cat', breed: 'Bengal', owner: 'Grace'},
];

const MOCK_PREDICTIONS: PredictedLocation[] = [
  {pet_id: 'luna', predicted_lat: 30.2675, predicted_lng: -97.7434, confidence: 0.87, zone_prediction: 'home'},
  {pet_id: 'max', predicted_lat: 30.2710, predicted_lng: -97.7441, confidence: 0.72, zone_prediction: 'park'},
  {pet_id: 'bella', predicted_lat: 30.2687, predicted_lng: -97.7426, confidence: 0.91, zone_prediction: 'home'},
];

const MOCK_ROUTE: OptimizedRoute = {
  ordered_waypoints: [
    {lat: 30.2677, lng: -97.7434, pet_id: 'luna', label: 'Luna', priority: 1},
    {lat: 30.2702, lng: -97.7421, pet_id: 'max', label: 'Max', priority: 1},
    {lat: 30.2667, lng: -97.7391, pet_id: 'bella', label: 'Bella', priority: 1},
  ],
  total_distance_km: 1.22,
  quantum_backend: 'mock-fallback',
  optimization_time_ms: 0,
};

// ---------------------------------------------------------------------------
// GraphQL queries
// ---------------------------------------------------------------------------

const PETS_QUERY = `
  query Pets {
    pets {
      id
      name
      species
      breed
      owner
    }
  }
`;

const PREDICT_MUTATION = `
  mutation PredictMovement($input: PredictionInput!) {
    predictMovement(input: $input) {
      predictions {
        pet_id
        predicted_lat
        predicted_lng
        confidence
        zone_prediction
      }
    }
  }
`;

const OPTIMIZE_ROUTE_MUTATION = `
  mutation OptimizeRoute($input: RouteInput!) {
    optimizeRoute(input: $input) {
      route {
        ordered_waypoints {
          lat
          lng
          pet_id
          label
          priority
        }
        total_distance_km
        quantum_backend
        optimization_time_ms
      }
    }
  }
`;

// ---------------------------------------------------------------------------
// API client
// ---------------------------------------------------------------------------

async function graphqlFetch<T>(
  query: string,
  variables?: Record<string, unknown>,
): Promise<T | null> {
  const urls = [API_URL, FALLBACK_URL];

  for (const url of urls) {
    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({query, variables}),
      });
      const json: GraphQLResponse<T> = await response.json();
      if (json.errors) {
        console.warn('[GUWABY API] GraphQL errors:', json.errors);
        return null;
      }
      return json.data ?? null;
    } catch (err) {
      console.warn(`[GUWABY API] Failed to reach ${url}:`, err);
    }
  }
  return null;
}

// ---------------------------------------------------------------------------
// Public API
// ---------------------------------------------------------------------------

export async function fetchPets(): Promise<Pet[]> {
  const data = await graphqlFetch<{pets: Pet[]}>(PETS_QUERY);
  return data?.pets ?? MOCK_PETS;
}

export async function predictMovement(
  petId: string,
  hour: number,
  dayOfWeek: number,
): Promise<PredictedLocation[]> {
  const data = await graphqlFetch<{
    predictMovement: {predictions: PredictedLocation[]};
  }>(PREDICT_MUTATION, {
    input: {pet_id: petId, hour, day_of_week: dayOfWeek},
  });
  return data?.predictMovement?.predictions ?? MOCK_PREDICTIONS;
}

export async function optimizeRoute(
  waypoints: Waypoint[],
): Promise<OptimizedRoute> {
  const data = await graphqlFetch<{
    optimizeRoute: {route: OptimizedRoute};
  }>(OPTIMIZE_ROUTE_MUTATION, {
    input: {waypoints, optimize_for: 'distance'},
  });
  return data?.optimizeRoute?.route ?? MOCK_ROUTE;
}
