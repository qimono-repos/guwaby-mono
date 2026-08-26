import React, {useState, useEffect, useCallback} from 'react';
import {StyleSheet, Text, View, Image} from 'react-native';
import {TVFocusGuideView} from '@amazon-devices/react-native-kepler';
import {Tile} from './components/Tile';
import {tiles} from './data/tiles';
import {PetFinderMap, LocationWaypoint} from './components/PetFinderMap';
import {QRCodeWidget} from './components/QRCodeWidget';
import {
  fetchPets,
  predictMovement,
  optimizeRoute,
  Pet,
  PredictedLocation,
  OptimizedRoute,
  Waypoint,
} from './services/api';

// Pet emoji by species
const SPECIES_EMOJI: Record<string, string> = {
  cat: '\uD83D\uDC31',
  dog: '\uD83D\uDC36',
};

// Convert predicted locations to map waypoints (percentage-based positioning)
function predictionsToWaypoints(
  predictions: PredictedLocation[],
): LocationWaypoint[] {
  // Use a bounding box centered on Austin, TX to map lat/lng to percentages
  const centerLat = 30.2672;
  const centerLng = -97.7431;
  const latRange = 0.012; // ~1.3km span
  const lngRange = 0.012;

  return predictions.map((p) => ({
    id: `pred-${p.pet_id}`,
    name: p.pet_id.charAt(0).toUpperCase() + p.pet_id.slice(1),
    type: 'home' as const,
    timeSpent: `${Math.round(p.confidence * 100)}% confidence`,
    timestamp: p.zone_prediction,
    xPercent: 20 + ((p.predicted_lng - centerLng + lngRange / 2) / lngRange) * 60,
    yPercent: 20 + ((centerLat + latRange / 2 - p.predicted_lat) / latRange) * 60,
    description: `Predicted: ${p.zone_prediction} (${Math.round(p.confidence * 100)}%)`,
  }));
}

// Convert optimized route to path overlay points
function routeToWaypoints(route: OptimizedRoute): LocationWaypoint[] {
  const centerLat = 30.2672;
  const centerLng = -97.7431;
  const latRange = 0.012;
  const lngRange = 0.012;

  return route.ordered_waypoints.map((w, i) => ({
    id: `route-${i}-${w.pet_id}`,
    name: w.label,
    type: 'home' as const,
    timeSpent: `Stop ${i + 1}`,
    timestamp: `Priority ${w.priority}`,
    xPercent: 20 + ((w.lng - centerLng + lngRange / 2) / lngRange) * 60,
    yPercent: 20 + ((centerLat + latRange / 2 - w.lat) / latRange) * 60,
    description: `${w.label} — stop ${i + 1} of ${route.ordered_waypoints.length}`,
  }));
}

export const App = () => {
  const [focusedTileId, setFocusedTileId] = useState<string>('home');
  const [pets, setPets] = useState<Pet[]>([]);
  const [predictions, setPredictions] = useState<PredictedLocation[]>([]);
  const [route, setRoute] = useState<OptimizedRoute | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);

  const focusedTile = tiles.find((t) => t.id === focusedTileId) || tiles[0];

  // Determine which waypoints to show on the map
  const getWaypoints = useCallback((): LocationWaypoint[] => {
    if (focusedTileId === 'predictions' && predictions.length > 0) {
      return predictionsToWaypoints(predictions);
    }
    if (focusedTileId === 'optimize-route' && route) {
      return routeToWaypoints(route);
    }
    // Default: use locationId mapping for home/park/vet tiles
    return [];
  }, [focusedTileId, predictions, route]);

  const activeLocationId = focusedTile.locationId || 'loc-home';
  const dynamicWaypoints = getWaypoints();

  // Fetch pets on mount
  useEffect(() => {
    fetchPets().then(setPets);
  }, []);

  // Handle tile focus — trigger quantum operations
  const handleTileFocus = useCallback(
    async (tileId: string) => {
      setFocusedTileId(tileId);

      if (tileId === 'predictions' && pets.length > 0) {
        setIsLoading(true);
        const now = new Date();
        // Predict for current hour, all pets
        const results = await Promise.all(
          pets.slice(0, 3).map((pet) =>
            predictMovement(pet.id, now.getHours(), now.getDay()),
          ),
        );
        setPredictions(results.flat());
        setIsLoading(false);
      }

      if (tileId === 'optimize-route' && pets.length > 0) {
        setIsLoading(true);
        // Build waypoints from pet home locations
        const waypoints: Waypoint[] = pets.slice(0, 5).map((pet, i) => ({
          lat: 30.2672 + (Math.random() - 0.5) * 0.005,
          lng: -97.7431 + (Math.random() - 0.5) * 0.005,
          pet_id: pet.id,
          label: pet.name,
          priority: i + 1,
        }));
        const result = await optimizeRoute(waypoints);
        setRoute(result);
        setIsLoading(false);
      }
    },
    [pets],
  );

  // Build the header content based on focused tile
  const renderHeader = () => {
    if (focusedTileId === 'home') {
      return (
        <>
          <View style={styles.headerTextContainer}>
            <Text style={styles.headerTitle}>Guwaby Pet Finder</Text>
            <Text style={styles.headerSubtitle}>
              Quantum-Powered Pet Tracking
            </Text>
          </View>
          <Image
            source={require('./assets/dog_avatar.png')}
            style={styles.petAvatar}
            resizeMode="cover"
            testID="pet-avatar"
          />
        </>
      );
    }

    if (focusedTileId === 'predictions' && predictions.length > 0) {
      return (
        <View style={styles.headerTextContainer}>
          <Text style={styles.focusedTitle}>QML Predictions</Text>
          <Text style={styles.focusedDescription}>
            {predictions.length} pet locations predicted via PennyLane quantum
            regression. Current hour: {new Date().getHours()}:00
          </Text>
        </View>
      );
    }

    if (focusedTileId === 'optimize-route' && route) {
      return (
        <View style={styles.headerTextContainer}>
          <Text style={styles.focusedTitle}>Optimized Route</Text>
          <Text style={styles.focusedDescription}>
            {route.ordered_waypoints.length} stops,{' '}
            {route.total_distance_km.toFixed(2)} km total. Solved in{' '}
            {route.optimization_time_ms.toFixed(0)}ms via{' '}
            {route.quantum_backend}.
          </Text>
        </View>
      );
    }

    return (
      <>
        <View style={styles.headerTextContainer}>
          <Text style={styles.focusedTitle}>
            {focusedTile.label.replace('\n', ' ')}
          </Text>
        </View>
        {focusedTile.description && (
          <Text style={styles.focusedDescription}>
            {focusedTile.description}
          </Text>
        )}
        {isLoading && (
          <Text style={styles.loadingText}>Computing with quantum backend...</Text>
        )}
      </>
    );
  };

  return (
    <View style={styles.screenContainer}>
      {/* Background Animated Pet Finder Map */}
      <PetFinderMap
        activeLocationId={activeLocationId}
        dynamicWaypoints={dynamicWaypoints}
      />

      {/* Floating QR Code Widget: Continue on Phone */}
      <QRCodeWidget />

      {/* Main Content Shell */}
      <View style={styles.contentOverlay}>
        {/* Header Hero Area */}
        <View style={styles.headerArea}>{renderHeader()}</View>

        {/* Horizontal Navigation Tile Row */}
        <TVFocusGuideView style={styles.tileRowContent}>
          {tiles.map((tile) => (
            <Tile
              key={tile.id}
              label={tile.label}
              icon={tile.icon}
              isFocused={focusedTileId === tile.id}
              onFocus={() => handleTileFocus(tile.id)}
              onBlur={() => {}}
              testID={`tile-${tile.id}`}
              accessibilityLabel={tile.accessibilityLabel}
              hasTVPreferredFocus={tile.id === 'home'}
              timeSpentProgress={tile.timeSpentProgress}
            />
          ))}
        </TVFocusGuideView>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  screenContainer: {
    flex: 1,
    backgroundColor: '#050D1A',
  },
  contentOverlay: {
    flex: 1,
    paddingHorizontal: 80,
    paddingTop: 120,
    paddingBottom: 60,
    justifyContent: 'space-between',
  },
  headerArea: {
    flex: 2,
    flexDirection: 'row',
    alignItems: 'flex-start',
    marginTop: 60,
  },
  headerTextContainer: {
    flex: 1,
  },
  headerTitle: {
    color: '#FFFFFF',
    fontSize: 90,
    lineHeight: 100,
    fontWeight: '800',
    textShadowColor: 'rgba(0, 0, 0, 0.8)',
    textShadowOffset: {width: 0, height: 4},
    textShadowRadius: 10,
  },
  headerSubtitle: {
    color: '#00E5FF',
    fontSize: 34,
    fontWeight: '600',
    marginTop: 12,
    textShadowColor: 'rgba(0, 0, 0, 0.8)',
    textShadowOffset: {width: 0, height: 2},
    textShadowRadius: 8,
  },
  petAvatar: {
    width: 210,
    height: 210,
    borderRadius: 42,
    marginLeft: 60,
    borderWidth: 3,
    borderColor: 'rgba(0, 229, 255, 0.8)',
    shadowColor: '#00E5FF',
    shadowOffset: {width: 0, height: 8},
    shadowOpacity: 0.7,
    shadowRadius: 20,
  },
  focusedTitle: {
    color: '#FFFFFF',
    fontSize: 80,
    lineHeight: 90,
    fontWeight: '800',
    width: 600,
    textShadowColor: 'rgba(0, 0, 0, 0.9)',
    textShadowOffset: {width: 0, height: 4},
    textShadowRadius: 12,
  },
  focusedDescription: {
    color: '#F1F5F9',
    fontSize: 40,
    lineHeight: 54,
    flex: 1,
    marginLeft: 40,
    paddingTop: 10,
    textShadowColor: 'rgba(0, 0, 0, 0.9)',
    textShadowOffset: {width: 0, height: 2},
    textShadowRadius: 10,
  },
  loadingText: {
    color: '#00E5FF',
    fontSize: 28,
    fontWeight: '600',
    marginTop: 16,
    fontStyle: 'italic',
  },
  tileRowContent: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    justifyContent: 'space-around',
    paddingVertical: 20,
  },
});
