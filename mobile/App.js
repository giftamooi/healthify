import { useEffect, useState } from 'react';
import { Linking, Text, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { NavigationContainer, DefaultTheme } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { useFonts, Nunito_600SemiBold, Nunito_700Bold, Nunito_800ExtraBold, Nunito_900Black } from '@expo-google-fonts/nunito';
import { AuthProvider, useAuth } from './src/context/AuthContext';
import { federatedTokenFromUrl } from './src/api/ApiService';
import { Icon } from './src/components/ui';
import { colors, font } from './src/theme';
import SplashScreen from './src/screens/SplashScreen';
import LoginScreen from './src/screens/LoginScreen';
import RegisterScreen from './src/screens/RegisterScreen';
import ProfileSetupScreen from './src/screens/ProfileSetupScreen';
import HomeScreen from './src/screens/HomeScreen';
import MedicinesScreen from './src/screens/MedicinesScreen';
import AddMedicineScreen from './src/screens/AddMedicineScreen';
import ApotekScreen from './src/screens/ApotekScreen';
import KondisiScreen from './src/screens/KondisiScreen';
import HubungkanTeduhScreen from './src/screens/HubungkanTeduhScreen';
import HubungkanTidurkuScreen from './src/screens/HubungkanTidurkuScreen';
import LupaPasswordScreen from './src/screens/LupaPasswordScreen';
import GantiPasswordScreen from './src/screens/GantiPasswordScreen';
import ProfileScreen from './src/screens/ProfileScreen';
import AkunBersamaScreen from './src/screens/AkunBersamaScreen';

const Stack = createNativeStackNavigator();
const Tab = createBottomTabNavigator();

const TAB_ICONS = { Beranda: 'home', Obat: 'pill', Apotek: 'map-pin', Kondisi: 'heart', Profil: 'user' };

function TabIcon({ name, focused, color }) {
  return (
    <View style={{ width: 48, height: 30, borderRadius: 15, alignItems: 'center', justifyContent: 'center', backgroundColor: focused ? colors.mint : 'transparent' }}>
      <Icon name={TAB_ICONS[name]} size={22} color={color} />
    </View>
  );
}

function MainTabs() {
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.muted,
        tabBarLabel: ({ color }) => <Text style={{ fontFamily: font.xbold, fontSize: 11, color }}>{route.name}</Text>,
        tabBarStyle: { backgroundColor: colors.white, borderTopColor: colors.line, borderTopWidth: 1.5 },
        tabBarIcon: ({ focused, color }) => <TabIcon name={route.name} focused={focused} color={color} />,
      })}
    >
      <Tab.Screen name="Beranda" component={HomeScreen} />
      <Tab.Screen name="Obat" component={MedicinesScreen} />
      <Tab.Screen name="Apotek" component={ApotekScreen} />
      <Tab.Screen name="Kondisi" component={KondisiScreen} />
      <Tab.Screen name="Profil" component={ProfileScreen} />
    </Tab.Navigator>
  );
}

// Tautan dari Teduh/TidurKu: healthify://federated?token=<token jaminan>
// Token disimpan sementara; layar Masuk menukarnya dengan token Healthify.
function FederatedLinkListener() {
  const { token, setPendingAssertion } = useAuth();
  useEffect(() => {
    const handle = (url) => {
      const assertion = federatedTokenFromUrl(url);
      if (assertion && !token) setPendingAssertion(assertion);
    };
    Linking.getInitialURL().then(handle).catch(() => {});
    const sub = Linking.addEventListener('url', ({ url }) => handle(url));
    return () => sub.remove();
  }, [token]);
  return null;
}

// Belum masuk -> Login/Daftar. Lokasi belum diisi -> Profil kesehatan. Sisanya -> tab utama.
function RootNavigator() {
  const { token, needsSetup } = useAuth();
  return (
    <Stack.Navigator screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.bg } }}>
      {!token ? (
        <>
          <Stack.Screen name="Login" component={LoginScreen} />
          <Stack.Screen name="Register" component={RegisterScreen} />
          <Stack.Screen name="LupaPassword" component={LupaPasswordScreen} />
        </>
      ) : needsSetup ? (
        <Stack.Screen name="Setup" component={ProfileSetupScreen} />
      ) : (
        <>
          <Stack.Screen name="Tabs" component={MainTabs} />
          <Stack.Screen name="AddMedicine" component={AddMedicineScreen} />
          <Stack.Screen name="EditProfile" component={ProfileSetupScreen} />
          <Stack.Screen name="HubungkanTeduh" component={HubungkanTeduhScreen} />
          <Stack.Screen name="HubungkanTidurku" component={HubungkanTidurkuScreen} />
          <Stack.Screen name="AkunBersama" component={AkunBersamaScreen} />
          <Stack.Screen name="GantiPassword" component={GantiPasswordScreen} />
          <Stack.Screen name="LupaPassword" component={LupaPasswordScreen} />
        </>
      )}
    </Stack.Navigator>
  );
}

const navTheme = { ...DefaultTheme, colors: { ...DefaultTheme.colors, background: colors.bg, primary: colors.primary } };

export default function App() {
  const [fontsLoaded] = useFonts({ Nunito_600SemiBold, Nunito_700Bold, Nunito_800ExtraBold, Nunito_900Black });
  const [minTimePassed, setMinTimePassed] = useState(false);
  useEffect(() => {
    const t = setTimeout(() => setMinTimePassed(true), 1200);
    return () => clearTimeout(t);
  }, []);
  const booting = !fontsLoaded || !minTimePassed;

  return (
    <SafeAreaProvider>
      <StatusBar style="dark" />
      {booting ? <SplashScreen /> : (
        <AuthProvider>
          <FederatedLinkListener />
          <NavigationContainer theme={navTheme}>
            <RootNavigator />
          </NavigationContainer>
        </AuthProvider>
      )}
    </SafeAreaProvider>
  );
}
