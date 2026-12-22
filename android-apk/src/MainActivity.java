package com.lapkamotors.garage;
import android.app.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.net.Uri;
import android.os.*;
import android.text.InputType;
import android.view.*;
import android.widget.*;
import java.util.*;
import java.io.*;
import java.net.*;
import java.time.*;
import java.time.format.DateTimeFormatter;
import org.json.*;
import static java.nio.charset.StandardCharsets.UTF_8;

public class MainActivity extends Activity {
 static final int gold=0xffe7c69f, bg=0xff101113, panel=0xff202227, white=0xfff8f6f1, muted=0xffb7bbc1;
 LinearLayout root,body,nav; ScrollView scroll;
 JSONObject cfg,car; JSONArray cars=new JSONArray(),records=new JSONArray();
 String token="",uid="",email="",selected="",page="login",previous="home";
 boolean busy=false;
 static String read(InputStream is)throws Exception{
  try(InputStream s=is;ByteArrayOutputStream b=new ByteArrayOutputStream()){
   byte[] buf=new byte[8192];int n;while((n=s.read(buf))!=-1)b.write(buf,0,n);return b.toString("UTF-8");
  }
 }
 public void onCreate(Bundle b){
  super.onCreate(b);local=new LocalStore(getApplicationContext());
  try{cfg=new JSONObject(read(getAssets().open("catalog.json")));}catch(Exception e){throw new RuntimeException(e);}
  root=new LinearLayout(this);root.setOrientation(1);root.setBackgroundColor(bg);
  root.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());return i;});
  scroll=new ScrollView(this);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
  body=new LinearLayout(this);body.setOrientation(1);body.setPadding(d(20),d(20),d(20),d(28));scroll.addView(body);
  nav=new LinearLayout(this);nav.setBackgroundColor(panel);root.addView(nav,-1,-2);setContentView(root);show("login");
 }
 int d(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
 GradientDrawable shape(int color){GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(d(14));return g;}
 void add(LinearLayout p,View v,int gap){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=d(gap);p.addView(v,lp);}
 TextView label(LinearLayout p,String s,int size,int color){
  TextView t=new TextView(this);t.setText(s);t.setTextColor(color);t.setTextSize(size);t.setLineSpacing(d(2),1);
  if(size>=19)t.setTypeface(Typeface.create("sans-serif-medium",0));add(p,t,7);return t;
 }
 LinearLayout card(){LinearLayout l=new LinearLayout(this);l.setOrientation(1);l.setBackground(shape(panel));l.setPadding(d(16),d(9),d(16),d(16));add(body,l,14);return l;}
 interface Task {void run()throws Exception;}
 void notice(String s){if(feedback!=null){feedback.setText(s);feedback.setVisibility(View.VISIBLE);return;}Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
 void attempt(Task t){if(busy)return;try{t.run();}catch(Exception e){notice(e instanceof IllegalArgumentException?e.getMessage():"Проверьте введённые данные");}}
 Button button(LinearLayout p,String s,boolean filled,Task t){
  Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setTextSize(15);b.setTextColor(filled?bg:gold);
  b.setPadding(d(10),d(9),d(10),d(9));b.setMinHeight(d(49));b.setBackground(new RippleDrawable(android.content.res.ColorStateList.valueOf(0x44777777),shape(filled?gold:0xff2b2d32),null));
  b.setOnClickListener(v->attempt(t));add(p,b,11);return b;
 }
 void action(String s,Task t){button(body,s,true,t);}
 EditText field(String s,String value,int type){
  label(body,s,14,muted);AutoCompleteTextView v=new AutoCompleteTextView(this);v.setInputType(type);v.setText(value);
  v.setSingleLine(true);v.setTextColor(white);v.setTextSize(17);v.setBackground(shape(panel));v.setMinHeight(d(50));v.setPadding(d(14),d(10),d(14),d(10));add(body,v,5);return v;
 }
 void choices(EditText e,List<String> items){
  AutoCompleteTextView a=(AutoCompleteTextView)e;a.setThreshold(1);a.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_dropdown_item_1line,items));
  a.setOnClickListener(v->a.showDropDown());
 }
 String val(EditText v){return v.getText().toString().trim();}
 int number(EditText v){try{int n=Integer.parseInt(val(v));if(n>=0)return n;}catch(Exception ignored){}throw new IllegalArgumentException("Введите целое неотрицательное число");}
 void image(LinearLayout p,String name,int height){
  try(InputStream in=getAssets().open(name+".png")){
   BitmapFactory.Options opts=new BitmapFactory.Options();opts.inSampleSize=2;Bitmap bmp=BitmapFactory.decodeStream(in,null,opts);
   ImageView iv=new ImageView(this);iv.setImageBitmap(bmp);iv.setScaleType(ImageView.ScaleType.FIT_CENTER);p.addView(iv,-1,d(height));
  }catch(Exception ignored){}
 }
 String title(JSONObject c){return c.optString("brand")+" "+c.optString("model");}
 String km(long n){return String.format(new Locale("ru"),"%,d км",n);}
 void photo(LinearLayout p,JSONObject c){
  String name=(c.optString("brand")+"_"+c.optString("model")).toLowerCase(Locale.ROOT).replace(" series","").replace(" ","").replace("insignia","instiga");
  if(name.matches("[a-z0-9_-]+"))image(p,name,145);
 }
 static class Problem extends Exception{Problem(String msg){super(msg);}}
 String api(String path,String method,JSONObject payload)throws Exception{
  HttpURLConnection h=(HttpURLConnection)new URL(cfg.getString("url")+path).openConnection();
  try{
   h.setConnectTimeout(12000);h.setReadTimeout(18000);h.setInstanceFollowRedirects(false);
   h.setRequestMethod(method);h.setRequestProperty("apikey",cfg.getString("key"));
   if(!token.isEmpty())h.setRequestProperty("Authorization","Bearer "+token);
   if(payload!=null){h.setDoOutput(true);h.setRequestProperty("Content-Type","application/json");try(OutputStream s=h.getOutputStream()){s.write(payload.toString().getBytes(UTF_8));}}
   int code=h.getResponseCode();
   if(code<200||code>=300){
    String reason="";
    try{reason=new JSONObject(read(h.getErrorStream())).optString("error_code");}catch(Exception ignored){}
    if("email_not_confirmed".equals(reason))throw new Problem("Подтвердите адрес по ссылке в письме.");
    if("invalid_credentials".equals(reason))throw new Problem("Неверная почта или пароль Supabase. Для локального профиля вернитесь ко входу по имени.");
    if(code>=500)throw new Problem("Сервис временно недоступен. Повторите позже.");
    throw new Problem(code==429?"Слишком много попыток. Попробуйте позже.":path.contains("auth/")?"Проверьте почту, пароль и подтверждение регистрации.":code==401?"Сеанс истёк. Войдите снова.":"Сервер отклонил запрос ("+code+"). Проверьте данные.");
   }return code==204?"":read(h.getInputStream());
  }finally{h.disconnect();}
 }
 void network(Task task,Runnable done){
  if(feedback!=null)feedback.setVisibility(View.GONE);busy=true;ProgressBar bar=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);bar.setIndeterminate(true);root.addView(bar,0,new LinearLayout.LayoutParams(-1,d(5)));
  new Thread(()->{
   String error=null;try{task.run();}catch(Exception e){error=e instanceof Problem?e.getMessage():!cloud?"Не удалось прочитать или сохранить данные на телефоне. Проверьте файлы и свободное место.":"Не удалось связаться с сервером. Проверьте интернет и обновите данные.";}
   final String msg=error;runOnUiThread(()->{busy=false;root.removeView(bar);if(isDestroyed())return;if(msg==null)done.run();else notice(msg);});
  }).start();
 }
 String query(String table){return "/rest/v1/"+table+"?user_id=eq."+Uri.encode(uid);}
 void load(String dest){
  if(!cloud){
   network(()->{JSONArray x=local.read("cars",uid),y=local.read("records",uid);cars=x;records=y;},()->show(dest));return;
  }
  show("loading");
  network(()->{
   JSONArray a=new JSONArray(api(query("cars"),"GET",null)),b=new JSONArray(api(query("records")+"&order=service_date.desc","GET",null));cars=a;records=b;
  },()->show(dest));
 }
 void save(String table,JSONObject current,JSONObject data,String dest)throws Exception{
  if(!cloud){network(()->local.save(table,uid,current,data),()->load(dest));return;}
  boolean insert=current==null;if(insert)data.put("user_id",uid);
  String path=insert?"/rest/v1/"+table:query(table)+"&id=eq."+Uri.encode(current.getString("id"));
  network(()->api(path,insert?"POST":data==null?"DELETE":"PATCH",data),()->load(dest));
 }
 void remove(String table,JSONObject obj,String name,String dest){
  new AlertDialog.Builder(this).setTitle("Удалить «"+name+"»?").setMessage(table.equals("cars")?"Будут удалены автомобиль и связанные записи. Отменить удаление нельзя.":"Отменить действие будет нельзя.").setNegativeButton("Отмена",null).setPositiveButton("Удалить",(dialog,i)->attempt(()->save(table,obj,null,dest))).show();
 }
 void logout(){token=uid=selected=email="";cars=new JSONArray();records=new JSONArray();car=null;show("login");}
  LocalStore local;
 boolean cloud=false;
 Uri accountDoc,garageDoc;
 Button firstDoc,secondDoc;
 TextView feedback;
 void pick(int id){
  Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE);
  startActivityForResult(i,id);
 }
 @Override protected void onActivityResult(int request,int result,Intent intent){
  super.onActivityResult(request,result,intent);
  if(result!=RESULT_OK||intent==null||intent.getData()==null||!page.equals("transfer"))return;
  if(request==41){accountDoc=intent.getData();firstDoc.setText("1. lapka_api.db   ✓");}
  if(request==42){garageDoc=intent.getData();secondDoc.setText("2. lapka_local.db   ✓");}
 }
 void localAuth(){
  boolean signup=page.equals("signup"),copy=page.equals("transfer");
  if(!copy)image(body,"lapka_logo",108);
  label(body,copy?"Перенос с ПК":signup?"Новый профиль":"Вход в гараж",28,white);
  label(body,copy?"Закройте Lapka Motors на ПК. Скопируйте оба файла из %LOCALAPPDATA%/LapkaMotors/data на телефон и выберите их ниже. Переносится только ваш профиль, без дальнейшей синхронизации. После переноса уберите копии из общей памяти.":signup?"Профиль и гараж сохранятся на этом телефоне.":"Введите имя и пароль профиля на этом телефоне. Если профиль на компьютере, сначала перенесите его.",15,muted);
  if(copy){
   accountDoc=garageDoc=null;
   firstDoc=button(body,"1. Выбрать lapka_api.db",false,()->pick(41));
   secondDoc=button(body,"2. Выбрать lapka_local.db",false,()->pick(42));
  }
  EditText user=field("Имя пользователя",email,InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
  EditText pass=field(signup?"Пароль · от 4 символов":"Пароль","",129);
  errorLabel();
  action(copy?"Перенести профиль":signup?"Зарегистрироваться":"Войти",()->{
   String name=val(user),pw=pass.getText().toString();
   if(name.isEmpty()||pw.isEmpty())throw new IllegalArgumentException("Введите имя и пароль.");
   if(copy&&(accountDoc==null||garageDoc==null||accountDoc.equals(garageDoc)))throw new IllegalArgumentException("Выберите два разных файла с ПК.");
   network(()->{
    String id;
    if(copy){
     try(InputStream one=getContentResolver().openInputStream(accountDoc);InputStream two=getContentResolver().openInputStream(garageDoc)){
      id=local.transfer(one,two,name,pw);
     }
    }else id=local.login(name,pw,signup);
    uid=id;email=name;
   },()->{accountDoc=garageDoc=null;pass.setText("");load("home");});
  });
  if(copy||signup)button(body,"Назад ко входу",false,()->show("login"));
  else{
   button(body,"Создать профиль",false,()->{email=val(user);show("signup");});
   button(body,"Перенести профиль с ПК",false,()->show("transfer"));
   button(body,"Вход через Supabase",false,()->{cloud=true;email="";show("login");});
  }
 }
 void errorLabel(){
  feedback=label(body,"",15,0xffffb4a3);
  feedback.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
  feedback.setVisibility(View.GONE);
 }
 void auth(){
  if(!cloud){localAuth();return;}

  image(body,"lapka_logo",138);
  boolean signup=page.equals("signup");label(body,signup?"Создать аккаунт":"Вход в гараж",30,white);
  label(body,"Supabase · для облачных аккаунтов по почте. Локальные профили хранятся отдельно.",16,muted);
  EditText mail=field("Электронная почта",email,33),pw=field("Пароль","",129);
  errorLabel();action(signup?"Зарегистрироваться":"Войти",()->{
   email=val(mail);String password=pw.getText().toString();
   if(!android.util.Patterns.EMAIL_ADDRESS.matcher(email).matches()||password.isEmpty())throw new IllegalArgumentException("Введите почту и пароль");
   JSONObject args=new JSONObject().put("email",email).put("password",password);
   network(()->{
    JSONObject session=new JSONObject(api("/auth/v1/"+(signup?"signup":"token?grant_type=password"),"POST",args));
    if(session.has("access_token")){uid=session.getJSONObject("user").getString("id");token=session.getString("access_token");}
   },()->{if(token.isEmpty()){notice("Проверьте почту для подтверждения регистрации");show("login");}else load("home");});
  });
  button(body,"Вход по имени",false,()->{cloud=false;email="";show("login");});button(body,signup?"Уже есть аккаунт":"Создать аккаунт",false,()->{email=val(mail);show(signup?"login":"signup");});
  if(!signup)button(body,"Забыли пароль?",false,()->{
   if(!android.util.Patterns.EMAIL_ADDRESS.matcher(val(mail)).matches())throw new IllegalArgumentException("Укажите почту");
   JSONObject a=new JSONObject().put("email",val(mail));network(()->api("/auth/v1/recover","POST",a),()->notice("Проверьте входящие письма"));
  });
 }
 void show(String dest){
  feedback=null;page=dest;body.removeAllViews();nav.removeAllViews();scroll.scrollTo(0,0);
  if(dest.equals("transfer")||dest.equals("login")||dest.equals("signup")){auth();return;}
  if(dest.equals("loading")){
   label(body,"Lapka Motors",30,gold);label(body,"Синхронизация гаража",20,white);
   action("Повторить загрузку",()->load("home"));button(body,"Выйти",false,this::logout);return;
  }
  car=cars.optJSONObject(0);
  for(int i=0;i<cars.length();i++)if(cars.optJSONObject(i).optString("id").equals(selected))car=cars.optJSONObject(i);
  if(car!=null)selected=car.optString("id");
  String[] keys={"home","garage","log","due","more"},names={"Главная","Гараж","Журнал","Сроки","Ещё"};
  label(body,"LAPKA   /   MOTORS",13,gold).setLetterSpacing(.15f);
  for(int i=0;i<keys.length;i++){
   String k=keys[i];boolean on=k.equals(dest);
   TextView t=new TextView(this);t.setText(names[i]);t.setTextSize(13);t.setTextColor(on?gold:muted);t.setGravity(Gravity.CENTER);t.setMinHeight(d(60));t.setSelected(on);
   if(on){label(body,names[i].equals("Сроки")?"Напоминания":names[i],29,white);t.setTypeface(Typeface.DEFAULT_BOLD);}
   t.setOnClickListener(v->attempt(()->show(k)));nav.addView(t,new LinearLayout.LayoutParams(0,-2,1));
  }
  if(dest.equals("more")){
   label(body,(cloud?"Supabase · ":"На телефоне · ")+email,17,muted);action("Обновить данные",()->load("home"));
   if(car!=null){
    label(body,title(car),21,white);
    button(body,"Типичные неисправности на Drom",false,()->open("https://www.google.com/search?q=",title(car)+" болячки site:drom.ru"));
    button(body,"Отзывы и неисправности",false,()->open("https://yandex.ru/search/?text=",title(car)+" неисправности отзывы"));
    for(String s:new String[]{"Автосервис","Шиномонтаж","Автоэлектрик","Кузовной ремонт","Замена масла","Автомойка"})
     button(body,s+"  ↗",false,()->open("https://yandex.ru/maps/?text=",s+" "+car.optString("brand")));
   }
   button(body,"Выйти из аккаунта",false,this::logout);return;
  }
  if(car==null){label(body,"Добавьте первый автомобиль, чтобы вести журнал и следить за сроками ТО.",17,muted);action("Добавить автомобиль",()->edit(null));return;}
  if(dest.equals("garage")){
   action("Добавить автомобиль",()->edit(null));
   for(int i=0;i<cars.length();i++){
    JSONObject c=cars.optJSONObject(i);LinearLayout l=card();
    label(l,title(c),22,white);label(l,c.optString("year")+" г.   ·   "+km(c.optInt("mileage")),16,muted);photo(l,c);
    button(l,c==car?"Открыть на главной":"Выбрать автомобиль",true,()->{selected=c.optString("id");show("home");});
    button(l,"Изменить",false,()->edit(c));
    button(l,"Удалить",false,()->remove("cars",c,title(c),"garage")).setTextColor(0xffffaaa0);
   }return;
  }
  if(dest.equals("home")){
   LinearLayout l=card();label(l,title(car),24,white);label(l,car.optString("year")+" г.",15,muted);photo(l,car);
   label(l,km(car.optInt("mileage")),30,gold);button(l,"Обновить пробег",false,this::mileage);
   action("Записать обслуживание",this::record);label(body,"Ближайшее ТО",22,white);due(car);button(body,"Все напоминания",false,()->show("due"));
  }else if(dest.equals("log")){
   label(body,title(car),18,gold);action("Добавить запись",this::record);boolean empty=true;
   for(int i=0;i<records.length();i++){
    JSONObject r=records.optJSONObject(i);if(!selected.equals(r.optString("car_id")))continue;empty=false;
    LinearLayout l=card();label(l,r.optString("service_type"),20,white);label(l,display(r.optString("service_date"))+"   ·   "+km(r.optInt("mileage")),15,gold);
    if(!r.isNull("note")&&!r.optString("note").isEmpty())label(l,r.optString("note"),16,muted);
    button(l,"Удалить запись",false,()->remove("records",r,r.optString("service_type"),"log"));
   }
   if(empty)label(body,"Здесь появится история обслуживания машины.",16,muted);
  }else{
   for(int i=0;i<cars.length();i++){JSONObject c=cars.optJSONObject(i);label(body,title(c),21,gold);due(c);}
  }
 }
 void open(String base,String q){startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(base+Uri.encode(q))));}
 String display(String date){try{return LocalDate.parse(date.substring(0,10)).format(DateTimeFormatter.ofPattern("dd.MM.yyyy"));}catch(Exception e){return date;}}
 void due(JSONObject c){
  HashSet<String> seen=new HashSet<>();boolean empty=true;
  for(int i=0;i<records.length();i++){
   JSONObject r=records.optJSONObject(i);String s=r.optString("service_type");
   if(!c.optString("id").equals(r.optString("car_id"))||!seen.add(s))continue;
   int days=r.optInt("interval_days"),dist=r.optInt("interval_km");if(days<=0&&dist<=0)continue;
   empty=false;LinearLayout l=card();label(l,s,18,white);boolean late=false;
   if(days>0)try{
    LocalDate next=LocalDate.parse(r.getString("service_date").substring(0,10)).plusDays(days);
    late=!next.isAfter(LocalDate.now());label(l,"По дате    "+display(next.toString()),16,muted);
   }catch(Exception e){label(l,"Проверьте дату в журнале",15,gold);}
   if(dist>0){long left=(long)r.optInt("mileage")+dist-c.optInt("mileage");late|=left<=0;label(l,left>0?"Осталось    "+km(left):"Пробег достигнут",16,muted);}
   if(late)label(l,"Пора обслужить",16,0xffffa28f);
  }
  if(empty)label(body,"В записи об обслуживании укажите интервал в днях или километрах.",16,muted);
 }
 void form(String name){previous=page;page="form";body.removeAllViews();scroll.scrollTo(0,0);button(body,"‹   Назад",false,()->show(previous));label(body,name,27,white);}
 void mileage(){
  form("Обновить пробег");int old=car.optInt("mileage");EditText m=field("Пробег, км",""+old,2);
  action("Сохранить",()->{if(number(m)<old)throw new IllegalArgumentException("Пробег меньше сохранённого");save("cars",car,new JSONObject().put("mileage",number(m)),"home");});
 }
 List<String> list(JSONArray a){List<String> items=new ArrayList<>();if(a!=null)for(int i=0;i<a.length();i++)items.add(a.optString(i));return items;}
 void edit(JSONObject c){
  form(c==null?"Новый автомобиль":"Изменить автомобиль");JSONObject brands=cfg.optJSONObject("BRANDS");
  EditText b=field("Марка",c==null?"":c.optString("brand"),1),m=field("Модель",c==null?"":c.optString("model"),1);
  choices(b,list(brands.names()));m.setOnFocusChangeListener((v,focus)->{if(focus)choices(m,list(brands.optJSONArray(val(b))));});
  EditText y=field("Год выпуска",c==null?"":c.optString("year"),2),km=field("Пробег, км",c==null?"":c.optString("mileage"),2);
  action("Сохранить",()->{
   if(val(b).isEmpty()||val(m).isEmpty()||number(y)<1886||number(y)>LocalDate.now().getYear()+1)throw new IllegalArgumentException("Проверьте марку, модель и год выпуска");
   save("cars",c,new JSONObject().put("brand",val(b)).put("model",val(m)).put("year",number(y)).put("mileage",number(km)),"garage");
  });
 }
 void record(){
  form("Обслуживание");label(body,title(car),18,gold);
  EditText s=field("Вид работы","",1);choices(s,list(cfg.optJSONArray("SERVICES")));
  LocalDate now=LocalDate.now();EditText date=field("Дата",display(now.toString()),1);date.setFocusable(false);
  date.setOnClickListener(v->new DatePickerDialog(this,(p,y,m,day)->date.setText(display(LocalDate.of(y,m+1,day).toString())),now.getYear(),now.getMonthValue()-1,now.getDayOfMonth()).show());
  EditText miles=field("Пробег при обслуживании, км",car.optString("mileage"),2);
  label(body,"Напомнить о следующем ТО",19,white);label(body,"Можно оставить оба поля пустыми.",14,muted);
  EditText days=field("Через сколько дней","",2),km=field("Через сколько километров","",2),note=field("Комментарий","",1);
  action("Сохранить запись",()->{
   if(val(s).isEmpty())throw new IllegalArgumentException("Выберите или введите вид работы");
   LocalDate when=LocalDate.parse(val(date),DateTimeFormatter.ofPattern("dd.MM.yyyy"));
   if(when.isAfter(LocalDate.now()))throw new IllegalArgumentException("Выберите прошедшую дату или сегодня");
   save("records",null,new JSONObject().put("car_id",car.get("id")).put("service_type",val(s)).put("service_date",when.toString()).put("mileage",number(miles)).put("interval_days",val(days).isEmpty()?JSONObject.NULL:number(days)).put("interval_km",val(km).isEmpty()?JSONObject.NULL:number(km)).put("note",val(note)),"log");
  });
 }
 public void onBackPressed(){if(busy)return;if(page.equals("form"))show(previous);else if(page.equals("login")&&cloud){cloud=false;email="";show("login");}else if(page.equals("signup")||page.equals("transfer"))show("login");else if(page.equals("home")||page.equals("login")||page.equals("loading"))super.onBackPressed();else show("home");}
}
