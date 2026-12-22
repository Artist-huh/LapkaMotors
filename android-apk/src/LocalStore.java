package com.lapkamotors.garage;

import android.content.*;
import android.database.Cursor;
import android.database.sqlite.*;
import org.json.*;
import java.util.*;
import java.io.*;
import at.favre.lib.crypto.bcrypt.BCrypt;
import static java.nio.charset.StandardCharsets.UTF_8;

final class LocalStore extends SQLiteOpenHelper {
 private final Context context;
 LocalStore(Context context) {
  super(context,"garage.db",null,1);
  this.context=context;
 }
 @Override public void onCreate(SQLiteDatabase db){
  db.execSQL("CREATE TABLE users(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)");
  db.execSQL("CREATE TABLE cars(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id TEXT NOT NULL,brand TEXT NOT NULL,model TEXT NOT NULL,year INTEGER,mileage INTEGER NOT NULL DEFAULT 0)");
  db.execSQL("CREATE TABLE records(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id TEXT NOT NULL,car_id INTEGER NOT NULL,service_type TEXT NOT NULL,service_date TEXT NOT NULL,mileage INTEGER NOT NULL DEFAULT 0,interval_days INTEGER,interval_km INTEGER,note TEXT NOT NULL DEFAULT '')");
  db.execSQL("CREATE TABLE expenses(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id TEXT NOT NULL,car_id INTEGER NOT NULL,category TEXT NOT NULL,expense_date TEXT NOT NULL,amount REAL NOT NULL,mileage INTEGER NOT NULL DEFAULT 0,note TEXT NOT NULL DEFAULT '')");
 }
 @Override public void onUpgrade(SQLiteDatabase db,int before,int after){throw new IllegalStateException();}
 private static String hash(String password){
  return BCrypt.with(BCrypt.Version.VERSION_2B).hashToString(12,password.toCharArray());
 }
 private static String verify(SQLiteDatabase db,String name,String password)throws Exception{
  try(Cursor c=db.rawQuery("SELECT id,password_hash FROM users WHERE username=?",new String[]{name})){
   if(c.moveToFirst()){
    String stored=c.getString(1);
    if(stored!=null && stored.matches("[$]2[aby][$](0[4-9]|1[0-4])[$].{53}") && BCrypt.verifyer().verify(password.toCharArray(),stored).verified)return c.getString(0);
   }
  }
  throw new MainActivity.Problem("Неверное имя или пароль. Для входа с ПК сначала перенесите профиль.");
 }
 private static String create(SQLiteDatabase db,String name,String encoded)throws Exception{
  ContentValues user=new ContentValues();user.put("username",name);user.put("password_hash",encoded);
  try{return String.valueOf(db.insertOrThrow("users",null,user));}
  catch(SQLiteConstraintException e){throw new MainActivity.Problem("Это имя уже занято на телефоне. Выберите другое имя или войдите.");}
 }
 String login(String name,String password,boolean signup)throws Exception{
  if(name.trim().isEmpty()||password.isEmpty())throw new MainActivity.Problem("Введите имя и пароль.");
  if(signup&&password.codePointCount(0,password.length())<4)throw new MainActivity.Problem("Пароль должен содержать минимум 4 символа.");
  if(password.getBytes(UTF_8).length>72)throw new MainActivity.Problem("Пароль слишком длинный. Максимум 72 байта UTF-8.");
  SQLiteDatabase db=getWritableDatabase();
  return signup?create(db,name,hash(password)):verify(db,name,password);
 }
 private static JSONArray rows(SQLiteDatabase db,String table,String owner)throws Exception{
  JSONArray result=new JSONArray();
  String order=table.equals("records")?"service_date DESC,id DESC":"id ASC";
  try(Cursor c=db.query(table,null,"user_id=?",new String[]{owner},null,null,order)){
   while(c.moveToNext()){
    JSONObject row=new JSONObject();
    for(int i=0;i<c.getColumnCount();i++){
     String col=c.getColumnName(i);
     switch(c.getType(i)){
      case Cursor.FIELD_TYPE_NULL: row.put(col,JSONObject.NULL);break;
      case Cursor.FIELD_TYPE_INTEGER: row.put(col,c.getLong(i));break;
      case Cursor.FIELD_TYPE_FLOAT: row.put(col,c.getDouble(i));break;
      default:row.put(col,c.getString(i));
     }
    }
    result.put(row);
   }
  }
  return result;
 }
 JSONArray read(String table,String owner)throws Exception{return rows(getReadableDatabase(),table,owner);}
 private static ContentValues values(String table,JSONObject data,String owner)throws Exception{
  ContentValues v=new ContentValues();v.put("user_id",owner);
  String fields=table.equals("cars")?"brand model year mileage":table.equals("records")?"car_id service_type service_date mileage interval_days interval_km note":"car_id category expense_date amount mileage note";
  for(String k:fields.split(" "))if(data.has(k)){
   if(data.isNull(k))v.putNull(k);else v.put(k,data.getString(k));
  }
  return v;
 }
 void save(String table,String owner,JSONObject current,JSONObject data)throws Exception{
  SQLiteDatabase db=getWritableDatabase();db.beginTransaction();
  try{
   if(current==null){
    if(table.equals("records")){
     try(Cursor c=db.rawQuery("SELECT id FROM cars WHERE id=? AND user_id=?",new String[]{data.getString("car_id"),owner})){
      if(!c.moveToFirst())throw new MainActivity.Problem("Автомобиль не найден.");
     }
    }
    db.insertOrThrow(table,null,values(table,data,owner));
   }else{
    String[] args={current.getString("id"),owner};
    int count;
    if(data==null){
     if(table.equals("cars"))for(String child:new String[]{"records","expenses"})db.delete(child,"car_id=? AND user_id=?",args);
     count=db.delete(table,"id=? AND user_id=?",args);
    }else count=db.update(table,values(table,data,owner),"id=? AND user_id=?",args);
    if(count!=1)throw new MainActivity.Problem("Запись не найдена. Обновите гараж.");
   }
   db.setTransactionSuccessful();
  }finally{db.endTransaction();}
 }
 private File copy(InputStream input)throws Exception{
  File file=File.createTempFile("import",".db",context.getCacheDir());
  try(InputStream in=input;OutputStream out=new FileOutputStream(file)){
   byte[] buffer=new byte[16384];int len,total=0;
   while((len=in.read(buffer))!=-1){
    if((total+=len)>64*1024*1024)throw new IOException();
    out.write(buffer,0,len);
   }
   return file;
  }catch(Exception e){file.delete();throw e;}
 }
 String transfer(InputStream account,InputStream garage,String name,String password)throws Exception{
  File users=null,vehicles=null;
  try(InputStream first=account;InputStream second=garage){
   users=copy(first);
   String old;
   try(SQLiteDatabase db=SQLiteDatabase.openDatabase(users.getPath(),null,SQLiteDatabase.OPEN_READONLY)){
    old=verify(db,name,password);
   }
   vehicles=copy(second);
   try(SQLiteDatabase source=SQLiteDatabase.openDatabase(vehicles.getPath(),null,SQLiteDatabase.OPEN_READONLY)){
    SQLiteDatabase dest=getWritableDatabase();dest.beginTransaction();
    try{
     String owner=create(dest,name,hash(password));
     Map<String,Long> ids=new HashMap<>();
     for(String table:new String[]{"cars","records","expenses"}){
      JSONArray arr=rows(source,table,old);
      for(int i=0;i<arr.length();i++){
       JSONObject row=arr.getJSONObject(i);
       if(!table.equals("cars")){
        Long id=ids.get(row.getString("car_id"));
        if(id==null)throw new MainActivity.Problem("Найдена запись без автомобиля. Проверьте копии баз.");
        row.put("car_id",id);
       }
       long id=dest.insertOrThrow(table,null,values(table,row,owner));
       if(table.equals("cars"))ids.put(row.getString("id"),id);
      }
     }
     dest.setTransactionSuccessful();return owner;
    }finally{dest.endTransaction();}
   }
  }catch(MainActivity.Problem e){throw e;}
  catch(Exception e){throw new MainActivity.Problem("Не удалось перенести профиль. Выберите lapka_api.db и lapka_local.db из одной папки ПК.");}
  finally{if(users!=null)users.delete();if(vehicles!=null)vehicles.delete();}
 }
}