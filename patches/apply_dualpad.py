from pathlib import Path
root = Path("DualPadManager/app/src/main")
def edit(rel, pairs):
    p = root / rel
    s = p.read_text()
    for old, new in pairs:
        if old not in s:
            raise SystemExit(f"Patch anchor not found in {rel}: {old[:90]!r}")
        s = s.replace(old, new, 1)
    p.write_text(s)

edit("AndroidManifest.xml", [
('<manifest xmlns:android="http://schemas.android.com/apk/res/android">',
 '<manifest xmlns:android="http://schemas.android.com/apk/res/android" xmlns:tools="http://schemas.android.com/tools">'),
('<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />',
 '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n    <uses-permission android:name="android.permission.PACKAGE_USAGE_STATS" tools:ignore="ProtectedPermissions" />')
])

edit("java/com/gamepadbridge/app/data/ProfileStore.kt", [
('    val controller: ControllerProfile? = null\n)',
 '    val controller: ControllerProfile? = null,\n    val targetPackage: String = ""\n)'),
('    suspend fun saveControllerProfile(id: String, controller: ControllerProfile) {',
 '''    suspend fun saveTargetPackage(id: String, targetPackage: String) {
        context.dataStore.edit { prefs ->
            val current = readProfiles(prefs[PROFILES_KEY], prefs[LEGACY_PROFILE_KEY])
            prefs[PROFILES_KEY] = encodeProfiles(current.map { if (it.id == id) it.copy(targetPackage = targetPackage.trim()) else it })
            prefs[ACTIVE_PROFILE_KEY] = id
            prefs.remove(LEGACY_PROFILE_KEY)
        }
    }

    suspend fun saveControllerProfile(id: String, controller: ControllerProfile) {'''),
('                .put("name", profile.name)',
 '                .put("name", profile.name)\n                .put("targetPackage", profile.targetPackage)'),
('                add(GameProfile(item.optString("id", UUID.randomUUID().toString()), item.optString("name", "Perfil"), controller))',
 '                add(GameProfile(item.optString("id", UUID.randomUUID().toString()), item.optString("name", "Perfil"), controller, item.optString("targetPackage", "")))')
])

edit("java/com/gamepadbridge/app/service/GamepadBridgeService.kt", [
('import android.app.NotificationManager',
 'import android.app.NotificationManager\nimport android.app.usage.UsageStatsManager\nimport android.app.AppOpsManager\nimport android.os.Process'),
('import kotlinx.coroutines.launch', 'import kotlinx.coroutines.launch'),
('''        val profile = ProfileStore(this).activeControllerProfile() ?: run {
            stopSelf()
            return
        }''',
 '''        val gameProfile = ProfileStore(this).activeProfileFlow.first() ?: run {
            stopSelf()
            return
        }
        val profile = gameProfile.controller ?: run { stopSelf(); return }
        val targetPackage = gameProfile.targetPackage.trim()'''),
('''                onLine = { line -> handleLine(line, keyMap, axisMap, axisRanges, mappedAxes) },''',
 '''                onLine = { line ->
                    val allowed = targetPackage.isBlank() || foregroundPackage() == targetPackage
                    if (allowed) handleLine(line, keyMap, axisMap, axisRanges, mappedAxes)
                    else releaseAllInputs(mappedAxes)
                },'''),
('    private fun parseRawValue(value: String): Int? = runCatching {',
 '''    private fun foregroundPackage(): String? {
        val appOps = getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
        @Suppress("DEPRECATION")
        val mode = appOps.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), packageName)
        if (mode != AppOpsManager.MODE_ALLOWED) return null
        val usage = getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
        val now = System.currentTimeMillis()
        return usage.queryUsageStats(UsageStatsManager.INTERVAL_DAILY, now - 15_000, now)
            ?.maxByOrNull { it.lastTimeUsed }?.packageName
    }

    private fun releaseAllInputs(mappedAxes: List<Int>) {
        val keys = synchronized(pressedKeyCodes) { pressedKeyCodes.toList().also { pressedKeyCodes.clear() } }
        keys.forEach { ShizukuBridge.injectKey(it, false, InputDevice.SOURCE_GAMEPAD) }
        val axes = mappedAxes.toIntArray()
        if (axes.isNotEmpty()) ShizukuBridge.injectAxisBatch(axes, FloatArray(axes.size), InputDevice.SOURCE_JOYSTICK)
    }

    private fun parseRawValue(value: String): Int? = runCatching {''')
])

edit("java/com/gamepadbridge/app/MainActivity.kt", [
('                            onDeleteProfile = { id -> coroutineScope.launch { profileStore.deleteProfile(id) } },',
 '                            onDeleteProfile = { id -> coroutineScope.launch { profileStore.deleteProfile(id) } },\n                            onSaveTargetPackage = { id, pkg -> coroutineScope.launch { profileStore.saveTargetPackage(id, pkg) } },\n                            onOpenUsageSettings = { startActivity(android.content.Intent(android.provider.Settings.ACTION_USAGE_ACCESS_SETTINGS)) },'),
('    onDeleteProfile: (String) -> Unit,\n    onMap: () -> Unit,',
 '    onDeleteProfile: (String) -> Unit,\n    onSaveTargetPackage: (String, String) -> Unit,\n    onOpenUsageSettings: () -> Unit,\n    onMap: () -> Unit,'),
('    val activeProfile = profiles.firstOrNull { it.id == activeProfileId } ?: profiles.firstOrNull()',
 '    val activeProfile = profiles.firstOrNull { it.id == activeProfileId } ?: profiles.firstOrNull()\n    var targetPackageText by remember(activeProfileId, profiles) { mutableStateOf(activeProfile?.targetPackage.orEmpty()) }'),
('        if (activeProfile != null) {\n            Spacer(Modifier.height(8.dp))',
 '''        if (activeProfile != null) {
            Spacer(Modifier.height(8.dp))
            OutlinedTextField(value = targetPackageText, onValueChange = { targetPackageText = it },
                label = { Text("Pacote do aplicativo permitido") }, placeholder = { Text("Ex.: com.roblox.client") },
                singleLine = true, modifier = Modifier.fillMaxWidth())
            Text("Vazio = todos os apps. Preencha o pacote para restringir este perfil.", style = MaterialTheme.typography.bodySmall)
            OutlinedButton(onClick = { onSaveTargetPackage(activeProfile.id, targetPackageText) }, modifier = Modifier.fillMaxWidth()) {
                Text("Salvar aplicativo permitido")
            }
            OutlinedButton(onClick = onOpenUsageSettings, modifier = Modifier.fillMaxWidth()) {
                Text("Conceder acesso ao uso dos apps")
            }''')
])
print("DualPad app-target filter patch applied.")
