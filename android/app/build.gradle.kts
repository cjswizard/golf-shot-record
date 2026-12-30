plugins { id("com.android.application") }

android {
    namespace = "io.github.cjswizard.golfchagok"
    compileSdk = 36
    defaultConfig {
        applicationId = "io.github.cjswizard.golfchagok"
        minSdk = 26
        targetSdk = 36
        versionCode = (System.getenv("VERSION_CODE") ?: "1").toInt()
        versionName = System.getenv("VERSION_NAME") ?: "1.0"
    }
    // 시험판은 늘 같은 열쇠로 서명 → 새 버전을 지우지 않고 덮어 설치 가능 (플레이스토어용 열쇠는 따로)
    signingConfigs {
        getByName("debug") {
            storeFile = file("debug.keystore")
            storePassword = "android"
            keyAlias = "androiddebugkey"
            keyPassword = "android"
        }
    }
    buildTypes {
        release { isMinifyEnabled = false }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies { implementation("androidx.core:core:1.13.1") }
